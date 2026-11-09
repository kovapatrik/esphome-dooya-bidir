#include "dooya_bidir_button.h"

#include "esphome/core/log.h"

namespace esphome::dooya_bidir {

static const char *const TAG = "dooya_bidir.button";

void DooyaBidirPairButton::press_action() {
  ESP_LOGI(TAG, "Pair requested");
  // TODO: send pair action, log/report the motor's address from the reply
}

}  // namespace esphome::dooya_bidir
