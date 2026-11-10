#include "dooya_bidir_button.h"

#include "esphome/core/log.h"

namespace esphome::dooya_bidir {

static const char *const TAG = "dooya_bidir.button";

void DooyaBidirPairButton::press_action() {
  if (!this->parent_->pair())
    ESP_LOGW(TAG, "Couldn't queue the pair request");
}

}  // namespace esphome::dooya_bidir
