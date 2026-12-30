package chipyard

import org.chipsalliance.cde.config.Config

/**
  * A physically bounded SmallBoom configuration for the Sky130 backend.
  *
  * The core remains the stock SmallBoom V3 tile. The inclusive L2 is reduced
  * to 64 KiB with two ways so that the generated memory geometry can be mapped
  * to the OpenRAM Sky130 macros available in the Ubuntu guest.
  */
class MeridianSmallBoomV3Sky130Config extends Config(
  new freechips.rocketchip.subsystem.WithInclusiveCache(
    nWays = 2,
    capacityKB = 64,
    subBankingFactor = 2
  ) ++
  new boom.v3.common.WithNSmallBooms(1) ++
  new chipyard.config.AbstractConfig
)
