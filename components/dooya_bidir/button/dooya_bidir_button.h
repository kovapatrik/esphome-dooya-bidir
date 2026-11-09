#pragma once

#include "esphome/components/button/button.h"
#include "../dooya_bidir.h"

namespace esphome::dooya_bidir {

class DooyaBidirPairButton : public button::Button, public Parented<DooyaBidir> {
 protected:
  void press_action() override;
};

}  // namespace esphome::dooya_bidir
