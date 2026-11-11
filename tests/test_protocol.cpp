#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "protocol.h"

using namespace esphome::dooya_bidir;

static int failures = 0;
#define CHECK(cond)                                              \
  do {                                                           \
    if (!(cond)) {                                               \
      std::printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
      failures++;                                                \
    }                                                            \
  } while (0)

static std::vector<uint8_t> from_hex(const char *hex) {
  std::vector<uint8_t> out;
  for (size_t i = 0; hex[i] && hex[i + 1]; i += 2)
    out.push_back(static_cast<uint8_t>(std::stoul(std::string(hex + i, 2), nullptr, 16)));
  return out;
}

// Bytes -> 32-bit words, little-endian (the convention of the vectors below)
static std::vector<uint32_t> to_words_le(const std::vector<uint8_t> &b) {
  std::vector<uint32_t> w(b.size() / 4);
  for (size_t i = 0; i < w.size(); i++)
    w[i] = b[4 * i] | (b[4 * i + 1] << 8) | (b[4 * i + 2] << 16) | (uint32_t(b[4 * i + 3]) << 24);
  return w;
}

// Test vectors from the xxtea-nostd crate (CC0): https://docs.rs/xxtea-nostd
// key, plaintext, ciphertext as hex bytes; words are little-endian.
static const char *const XXTEA_VECTORS[][3] = {
    {"00000000000000000000000000000000", "0000000000000000", "ab043705808c5d57"},
    {"0102040810204080fffefcf8f0e0c080", "0000000000000000", "d1e78be2c746728a"},
    {"9e3779b99b9773e9b979379e6b695156", "ffffffffffffffff", "67ed0ea8e8973fc5"},
    {"0102040810204080fffefcf8f0e0c080", "fffefcf8f0e0c080", "8c3707c01c7fccc4"},
    {"ffffffffffffffffffffffffffffffff", "157c13a850ba5e57306d7791", "b2601cefb078b772abccba6a"},
    {"9e3779b99b9773e9b979379e6b695156", "157c13a850ba5e57306d7791", "579016d143ed6247ac6710dd"},
    {"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", "0102040810204080fffefcf8f0e0c080", "c0a19f06ebb0d63925aa27f74cc6b2d0"},
    {"9e3779b99b9773e9b979379e6b695156", "0102040810204080fffefcf8f0e0c080", "01b815fd2e4894d13555da434c9d868a"},
    {"0102040810204080fffefcf8f0e0c080", "157c13a850ba5e57306d77916fa2c37be1949616",
     "51f0ffeb46012a245e0c6c4fa097db27caec698d"},
    {"9e3779b99b9773e9b979379e6b695156", "690342f45054a708c475c91db77761bc01b815fd2e4894d1",
     "759e5b212ee58be734d610248e1daa1c9d0647d428b4f95a"},
    {"9e3779b99b9773e9b979379e6b695156", "3555da434c9d868a1431e73e73372fc0688e09ce11d00b6fd936a764",
     "8e63ae7d8a119566990eb756f16abf94ff87359803ca12fbaa03fdfb"},
    {"0102040810204080fffefcf8f0e0c080", "db9af3c96e36a30c643c6e97f4d75b7a4b51a40e9d8759e581e3c40b341b4436",
     "5ef1b6e010a2227ba337374b59beffc5263503054745fb513000641e2c7dd107"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4100000000000000", "014e7a34874eeb29"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142000000000000", "e9d39f636e9ed090"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142430000000000", "d20ec51c06feaf0e"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142434400000000", "b1551d6ffcd4b61b"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142434445000000", "0ff91e518b9837e3"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142434445460000", "7003fc98b6788a77"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142434445464700", "93951ad360650022"},
    {"6a6f686e636b656e64616c6c6a6f686e", "4142434445464748", "cdeb72b9c903ce52"},
};

static void test_xxtea_reference() {
  for (const auto &vec : XXTEA_VECTORS) {
    auto key = to_words_le(from_hex(vec[0]));
    auto plain = to_words_le(from_hex(vec[1]));
    auto cipher = to_words_le(from_hex(vec[2]));

    auto v = plain;
    CHECK(xxtea_encrypt(v.data(), v.size(), key.data(), XXTEA_STANDARD_BASE_ROUNDS));
    CHECK(v == cipher);

    CHECK(xxtea_decrypt(v.data(), v.size(), key.data(), XXTEA_STANDARD_BASE_ROUNDS));
    CHECK(v == plain);
  }

  uint32_t one[1] = {0}, key[4] = {0};
  CHECK(!xxtea_encrypt(one, 1, key));
  CHECK(!xxtea_decrypt(one, 1, key));
}

static void test_crc16() {
  const uint8_t check[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
  CHECK(crc16(check, sizeof(check)) == 0xAEE7);  // RevEng check value for CRC-16/CMS
  CHECK(crc16(nullptr, 0) == 0xFFFF);              // empty input = init
}

static void test_packet_encryption() {
  CHECK(packet_encryption(PacketType::ONEWAY) == Encryption::NETWORK_KEY);
  CHECK(packet_encryption(PacketType::TWOWAY) == Encryption::NETWORK_KEY);
  CHECK(packet_encryption(PacketType::ACK) == Encryption::NONE);
  CHECK(static_cast<uint8_t>(packet_encryption(uint16_t{0x2000})) == 2);  // unknown values pass through
}

static const uint8_t TEST_KEY_BYTES[16] = {0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08,
                                           0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10};

static bool same(const Message &a, const Message &b) {
  return a.type == b.type && a.counter == b.counter && a.src == b.src && a.dst == b.dst && a.groups == b.groups &&
         a.payload == b.payload;
}

static void test_encode_decode_roundtrip() {
  uint32_t key[4];
  key_from_bytes(TEST_KEY_BYTES, key);

  Message twoway;
  twoway.type = PacketType::TWOWAY;
  twoway.counter = 0x1234;
  twoway.src = 0x78DA1CD5;
  twoway.dst = 0x0CCB3466;
  twoway.groups = 1;
  twoway.payload = {0x05, 0x01, 0x53};

  // payload sizes 0..20 cover every leftover (0-3 plaintext bytes after the whole words)
  for (size_t n = 0; n <= 20; n++) {
    Message m = twoway;
    m.payload.assign(n, 0xA5);
    auto frame = encode(m, key);
    CHECK(!frame.empty());
    CHECK(frame[0] == frame.size() - 3);  // length byte excludes itself and the CRC
    Message out;
    CHECK(decode(frame.data(), frame.size(), key, out));
    CHECK(same(m, out));
    // without CRC (as delivered by the CC1101 in variable-length mode)
    CHECK(decode(frame.data(), frame.size() - 2, key, out));
    CHECK(same(m, out));
  }

  // size limits: MAX_PAYLOAD fills exactly the 64-byte FIFO, one more byte is rejected
  {
    Message m = twoway;
    m.payload.assign(MAX_PAYLOAD, 0x11);
    auto f = encode(m, key);
    CHECK(f.size() == MAX_FRAME && f[0] == MAX_BODY);
    CHECK(!m.payload.push_back(0x11));  // the payload type holds no more than MAX_PAYLOAD
    CHECK(m.payload.size() == MAX_PAYLOAD);
  }

  // encrypted: the src/dst bytes are not visible in plaintext
  auto frame = encode(twoway, key);
  CHECK(frame[1] == 0x12 && frame[2] == 0xE1);  // flags stay readable, big-endian
  CHECK(!(frame[5] == 0x78 && frame[6] == 0xDA && frame[7] == 0x1C && frame[8] == 0xD5));

  // corrupted body is caught by the CRC (only when the CRC is present)
  Message out;
  auto bad = frame;
  bad[bad.size() - 1] ^= 1;
  CHECK(!decode(bad.data(), bad.size(), key, out));
  bad = frame;
  bad[6] ^= 1;
  CHECK(!decode(bad.data(), bad.size(), key, out));

  // ACK: no counter, not encrypted
  Message ack = make_ack(twoway);
  CHECK(ack.type == PacketType::ACK && ack.src == twoway.dst && ack.dst == twoway.src);
  auto ack_frame = encode(ack, key);
  CHECK(ack_frame.size() == 1 + 2 + 4 + 4 + 2 + 1 + 2);
  CHECK(ack_frame[1] == 0x42 && ack_frame[2] == 0xC1);  // ACK flags, big-endian
  CHECK(ack_frame[3] == 0x0C && ack_frame[4] == 0xCB && ack_frame[5] == 0x34 && ack_frame[6] == 0x66);  // src, plaintext
  CHECK(decode(ack_frame.data(), ack_frame.size(), key, out));
  CHECK(same(ack, out) && out.counter == 0);
}

static Payload payload_hex(const char *hex) {
  auto bytes = from_hex(hex);
  Payload p;
  p.assign(bytes.begin(), bytes.end());
  return p;
}

static Message reply_from_hex(const char *hex) {
  Message m;
  m.type = PacketType::TWOWAY;
  m.src = 0x0CCB3466;
  m.dst = 0x78DA1CD5;
  m.groups = 1;
  m.payload = payload_hex(hex);
  return m;
}

static void test_builders() {
  Message m = make_action(0x78DA1CD5, 0x0CCB3466, ACT_STOP);
  CHECK(m.type == PacketType::TWOWAY && m.dst == 0x0CCB3466);
  CHECK(m.payload == payload_hex("02030300"));
  CHECK(make_move(1, 2, 20, -1).payload == payload_hex("0204401400"));
  CHECK(make_move(1, 2, -1, 90).payload == payload_hex("020420005a"));
  CHECK(make_move(1, 2, -1, -1).payload.empty());
  CHECK(make_read(1, 2, 1, REG_SENSITIVITY).payload == payload_hex("050153"));
}

static void test_incoming() {
  // pair reply: ACK type with payload 00 <code>
  Message pair = reply_from_hex("0003");
  pair.type = PacketType::ACK;
  uint8_t code = 0;
  CHECK(parse_pair_reply(pair, code) && code == 0x03);
  pair.payload = payload_hex("0005");
  CHECK(parse_pair_reply(pair, code) && code == 0x05);
  pair.payload = payload_hex("00");                     // plain ACK
  CHECK(!parse_pair_reply(pair, code));
  pair.payload = payload_hex("000300");
  CHECK(!parse_pair_reply(pair, code));
  pair.payload = payload_hex("0103");                   // not OP_STATUS
  CHECK(!parse_pair_reply(pair, code));
  CHECK(!parse_pair_reply(reply_from_hex("0003"), code));  // right payload, but TWOWAY

  // read replies, taken from own blindding logs
  ReadReply r;
  MotorState st;

  // automatic report after a move: 0x02-0x05 -> status idle, position 0x50.0x36 = 80.2 %
  CHECK(parse_read_reply(reply_from_hex("0404021c005036"), r));
  CHECK(r.reg == 0x02 && r.len == 4);
  CHECK(apply_read_reply(r, st) == (FIELD_STATUS | FIELD_POSITION));
  CHECK(st.status == STATUS_IDLE);
  CHECK(st.position.has_value() && *st.position > 80.21f && *st.position < 80.22f);
  CHECK(!st.direction.has_value());

  // 0x40-0x47: direction normal at 0x45
  CHECK(parse_read_reply(reply_from_hex("0408400300000000010302"), r));
  CHECK(apply_read_reply(r, st) == FIELD_DIRECTION);
  CHECK(st.direction == DIR_NORMAL);

  // 0x50-0x53: rewind on (0x52), sensitivity mode I (0x53 = 00)
  CHECK(parse_read_reply(reply_from_hex("04045000000100"), r));
  CHECK(apply_read_reply(r, st) == (FIELD_REWIND | FIELD_SENSITIVITY));
  CHECK(st.rewind == true && st.sensitivity == SENS_MEDIUM);

  // 0x85: signal repeater = bit 3, other bits ignored
  CHECK(parse_read_reply(reply_from_hex("04018508"), r));
  CHECK(apply_read_reply(r, st) == FIELD_REPEATER);
  CHECK(st.repeater == true);
  CHECK(parse_read_reply(reply_from_hex("040185f7"), r));
  CHECK(apply_read_reply(r, st) == FIELD_REPEATER);
  CHECK(st.repeater == false);

  // 0x11-0x18: model "DM45EV/S"
  CHECK(parse_read_reply(reply_from_hex("040811444d343545562f53"), r));
  CHECK(apply_read_reply(r, st) == FIELD_MODEL);
  CHECK(st.model == "DM45EV/S");
  // shorter model, NUL padded
  CHECK(parse_read_reply(reply_from_hex("040811444d343500000000"), r));
  CHECK(apply_read_reply(r, st) == FIELD_MODEL);
  CHECK(st.model == "DM45");

  // reply not covering any known register: parsed, nothing updated
  CHECK(parse_read_reply(reply_from_hex("0408380000000000960000"), r));
  CHECK(apply_read_reply(r, st) == 0);

  // partial coverage: only the first position byte -> position not updated
  MotorState st2;
  CHECK(parse_read_reply(reply_from_hex("04020300ff"), r));  // 0x03-0x04
  CHECK(apply_read_reply(r, st2) == FIELD_STATUS);
  CHECK(st2.status == STATUS_IDLE && !st2.position.has_value());

  // malformed
  CHECK(!parse_read_reply(reply_from_hex("0504 02"), r));        // a read request, not a reply
  CHECK(!parse_read_reply(reply_from_hex("04080200"), r));       // fewer data bytes than LEN
  CHECK(!parse_read_reply(reply_from_hex("0400 02"), r));        // LEN 0
}

// Real frames captured with the ESPHome cc1101 (length byte re-added, no CRC: the CC1101 drops it).
// Remote 126CBB5E, Stop button pressed (sent 3x with increasing counter).
static void test_decode_captures() {
  uint32_t key[4];
  key_from_bytes(DOOYA_DEFAULT_KEY, key);

  const struct {
    const char *frame;
    uint16_t counter;
  } captures[] = {
      {"1212C1AEFEA724925A065181B60650A8F8D30B", 0x0A8C},
      {"1212C1315E1DF637557EE04CF3D6A590CA52A8", 0x0A8D},
      {"1212C115062829FE379CA5C65282C535E9709B", 0x0A8E},
  };
  for (const auto &c : captures) {
    std::string h;
    for (const char *p = c.frame; *p; p++)
      if (*p != ' ')
        h += *p;
    auto frame = from_hex(h.c_str());
    Message m;
    CHECK(decode(frame.data(), frame.size(), key, m));
    CHECK(m.type == PacketType::ONEWAY);
    CHECK(m.counter == c.counter);
    CHECK(m.src == 0x126CBB5E && m.dst == 0x126CBB5E && m.groups == 1);
    CHECK(m.payload == payload_hex("02020300"));

    // encode() must reproduce the exact bytes (without the CRC the radio dropped)
    auto again = encode(m, key);
    CHECK(again.size() == frame.size() + CRC_SIZE);
    CHECK(std::vector<uint8_t>(again.begin(), again.end() - CRC_SIZE) == frame);
  }
}

static void test_payload_builders() {
  // TODO: e.g. make_read(REG_SENSITIVITY, 1) == {0x05, 0x01, 0x53}
}

int main() {
  test_xxtea_reference();
  test_crc16();
  test_packet_encryption();
  test_encode_decode_roundtrip();
  test_builders();
  test_incoming();
  test_decode_captures();
  test_payload_builders();
  std::printf(failures ? "%d failure(s)\n" : "all passed\n", failures);
  return failures ? 1 : 0;
}
