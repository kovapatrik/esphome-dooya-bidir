#pragma once

#include "esphome/components/button/button.h"
#include "../dooya_bidir.h"

namespace esphome::dooya_bidir {

// ACT_PAIR: bridge button, pairs a motor in P2 mode. Any other action: sent to `motor_`.
class DooyaBidirButton : public button::Button, public Parented<DooyaBidir> {
 public:
  void set_action(DooyaAction action) { this->action_ = action; }
  void set_motor(DooyaMotor *motor) { this->motor_ = motor; }

 protected:
  void press_action() override;

  DooyaAction action_{ACT_PAIR};
  DooyaMotor *motor_{nullptr};
};

}  // namespace esphome::dooya_bidir
