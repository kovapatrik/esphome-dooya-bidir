import esphome.codegen as cg
from esphome.components import button

from .. import BRIDGE_SCHEMA, CONF_DOOYA_BIDIR_ID, DooyaBidir, dooya_bidir_ns

DEPENDENCIES = ["dooya_bidir"]

# Pairing isn't bound to a known motor address, so this belongs to the bridge.
DooyaBidirPairButton = dooya_bidir_ns.class_(
    "DooyaBidirPairButton", button.Button, cg.Parented.template(DooyaBidir)
)

CONFIG_SCHEMA = button.button_schema(DooyaBidirPairButton).extend(BRIDGE_SCHEMA)


async def to_code(config):
    var = await button.new_button(config)
    await cg.register_parented(var, config[CONF_DOOYA_BIDIR_ID])
