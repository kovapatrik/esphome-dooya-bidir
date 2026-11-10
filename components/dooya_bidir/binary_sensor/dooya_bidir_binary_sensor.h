#pragma once

#include "esphome/components/binary_sensor/binary_sensor.h"
#include "esphome/core/component.h"
#include "../dooya_bidir.h"

namespace esphome::dooya_bidir {

// ON while the motor answers
class DooyaConnectedBinarySensor : public binary_sensor::BinarySensor, public Component, public DooyaDevice {
 public:
  void dump_config() override;
  void on_availability_changed(bool online) override { this->publish_state(online); }
};

}  // namespace esphome::dooya_bidir
