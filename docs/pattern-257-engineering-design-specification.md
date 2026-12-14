# Pattern 257 Engineering Design Specification

This document is the bridge between cross-functional discovery and buildable
CAD. Discovery evidence may propose functions, but it does not automatically
define safe dimensions, interfaces, materials, or manufacturing details.

## Current intent

Pattern 257 is a **portable, hand-carried water-quality screening instrument**
with local display/control and a provisional Bluetooth data link. The current
CadQuery package is a conceptual envelope model, not a manufacturing release.

## Evidence to upload or approve

- pH, conductivity, and turbidity sensor datasheets and dimensional drawings
- PCB schematic, board outline, connectors, mounting holes, and processor choice
- Battery chemistry, capacity, charger, protection circuit, and certification needs
- Bluetooth module, antenna keep-out, protocol, pairing, and security needs
- Water inlet/outlet path, flow rate, seals, cleaning method, and ingress target
- Enclosure material, manufacturing process, fasteners, tolerances, and service plan
- Display, buttons, cable routing, calibration procedure, and acceptance tests
- Carrying weight, operating time, environmental range, and field-use constraints

## Release rule

Until these items are supported by source evidence or engineering approval, the
system must mark dimensions and component models as `provisional_envelope` and
must not describe the package as build-ready.

