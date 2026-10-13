# BakkyTrack v2.4.8 — Stability Update

This update targets freezes and micro-stutters that could occur during Rocket League, especially when overlays and controller features were enabled.

## Changes

- Controller input is now handled by a single reader thread. The controller overlay, hotkeys, and other components share one state snapshot instead of accessing SDL concurrently.
- XInput is checked before HID/SDL scans. When no controller is connected, device scans are heavily throttled to avoid unnecessary background work.
- Overlay timers now stop when an overlay is hidden, including controller polling, animations, scoreboard refreshes, and always-on-top checks.
- Fixed Windows click-through overlay behavior and foreground handling so overlays do not steal focus from Rocket League.
- The controller hotkey binding dialog now shuts down cleanly when closed.
- Improved shutdown handling: stops the controller reader, cancels pending background tasks, and explicitly exits the Qt application loop.

## Windows Startup Fix

The previous packaged build could fail to launch on some systems with a QtWidgets error similar to: “The specified procedure could not be found.”

This was caused by conflicting external ICU DLLs being included during packaging. Those DLLs are no longer bundled, allowing Qt to use the Windows runtime correctly.

## Rocket League Server Compatibility

- Updated the BakkyTrack MMR server for the current Rocket League PsyNet build (`260825.79374.526531`).
- Updated the PsyNet build ID to `-1887694083`; the feature set remains `PrimeUpdate59_1`.
- The server health endpoint now reports the active Rocket League version values, making future compatibility checks easier.

## Validation

- Python compilation completed successfully.
- The packaged executable launches successfully and its BakkyTrack window remains responsive.
- Controller reader tested without a connected device: no continuous device enumeration.
- Qt shutdown test completed successfully with exit code 0.

## Please Test In-Game

Please test a Rocket League session with both the overlay and controller features enabled. This update addresses the identified sources of excess background work and concurrent input access, but a full match is still needed to confirm the freezes are gone on every setup.

## Installation

Download `Setup_BakkyTrack_v2.4.8.exe`, close BakkyTrack if it is already running, then install normally.
