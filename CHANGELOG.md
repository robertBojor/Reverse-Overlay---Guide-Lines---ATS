# Changelog

## 0.5.3

**Changed**
- **New line models, made from scratch.** The models, textures and materials
  are now generated entirely by `tools/make_assets.py`. The third-party model
  files they used to be built from are gone from the source and the packages.
- The reverse lines are low strips with sloped sides, slightly wider at the
  ground. The forward line is a flat ribbon.
- The plugin works as before. Older plugins work with the new mod too.
- **American Truck Simulator 1.62.3.2 and Euro Truck Simulator 2 1.62.4.2** are
  verified in game.

**Upgrading**
- Let Steam update the Workshop item, or replace the local `.scs`. Updating the
  plugin is optional; it adds the newer 1.62 builds to the verified list.

## Game support, 2026-12-02 (no new release)

- **American Truck Simulator 1.62.2.2 and Euro Truck Simulator 2 1.62.3.3**
  work with 0.5.2 unchanged; both are verified in game. ETS2 1.62 moved the
  same vehicle field ATS 1.62 did, which the 0.5.1 wildcard already covers,
  so ETS2 1.62 needs plugin 0.5.1 or newer.
- Both builds are added to the verified list in the source. Until the next
  release, the 0.5.2 log still calls them "not yet verified"; that is only
  a log line.

## 0.5.2

**Changed**
- **Better crash reports.** When drawing the lines fails, the log now says
  which engine step failed, what kind of error it was and where in the game
  or another module it happened. The message also goes to the game's own
  log (`game.log.txt`).
- On a game build that hasn't been tested in game, the log records the
  executable's SHA-256, so a report shows exactly which build it came from.
- The log lists the other files in the `plugins` folder, since another
  plugin hooking the same code is a common cause of problems.
- Nothing changes in game.

**Upgrading**
- Run the new `Install.bat`. Neither Workshop item needs an update.

## 0.5.1

**Changed**
- **American Truck Simulator 1.62.** ATS 1.62.1.1 moved a vehicle field that
  the render-hook pattern included, so that byte is now a wildcard. All five
  engine patterns match exactly once in ATS 1.62.1.1, ATS 1.61.3.18 and ETS2
  1.61.1.9. ATS 1.62.1.1 is verified in game.
- The local `.scs` mod packages list 1.62 as a compatible game version, so
  the Mod Manager no longer flags them on 1.62. The Workshop items already
  worked with any game version.

**Upgrading**
- Run the new `Install.bat`. Neither Workshop item needs an update.

## 0.5.0

**New**
- **Euro Truck Simulator 2.** All five engine patterns match ETS2 1.61.1.9
  exactly once, so the same plugin draws the reverse guide lines and the
  forward line in ETS2; that build is verified in game. ETS2 has its own
  Workshop item, **Backing & Lane Prediction - ETS2**, with the same models.
- **One installer for both games.** `Install.bat` finds ATS and ETS2 through
  Steam and installs into every game it finds; `install.ps1 -Game ats|ets2`
  picks one. `Uninstall.bat` removes the plugin from both.

**Changed**
- Settings, log and mode file go to the Documents folder of the game the
  plugin runs in (`Documents\Euro Truck Simulator 2` in ETS2). ATS keeps its
  files where they were.
- The release zip is now `Backing_Lane_Prediction_v<version>.zip` and carries
  both local mod packages in `optional/`.
- The settings header, log header and the missing-model message name the mod
  without the game.

**Upgrading**
- ATS: run the new `Install.bat`. The ATS Workshop item is unchanged.

## 0.4.0

**Changed**
- **One blue forward line replaces the red and green forward markers.** In a
  forward gear a light blue, see-through line (75 % opacity) runs from the
  middle of the front axle along the path the truck will take, so its curve
  starts where the truck is. It is 25 m long when slow and
  `speed × 1.2 s` at speed, at most 40 m, and stops after a quarter turn.
- **True at highway speed.** Up to 5 m/s the curve comes from the front-wheel
  angles; from 10 m/s it comes from the truck's measured turn rate over its
  speed, blended in between. At speed the tyres slip, so the wheel angles
  alone over-bent the line on long curves.
- **New `[forward]` settings:** `min_length_m`, `length_time_s`,
  `max_length_m`, `width_m`, `height_m`, `steering_smoothing_s`. The forward
  dot settings of 0.2.0 - 0.3.0 are ignored without complaint;
  `dot_height_m` still sets the height.
- The mod description in the Mod Manager and the top of the Workshop page now
  say that the plugin is a separate download.

**Upgrading**
- **Update both parts.** The plugin needs the new `line_blue` model from the
  Workshop item (Steam updates it on its own) or the new `.scs`. Until then
  the reverse lines still work and the log reports *"Could not create
  /model/rto_guides/line_blue.pmd"*. The updated mod keeps the dot models, so
  older plugins keep working with it.
- Your settings file is kept; delete it to get a fresh commented copy with
  the new `[forward]` settings.

## 0.3.0

**New**
- **The forward dots stretch into lines with speed.** Each dot becomes a line
  along the path its corner will take, centred on the same point and curving
  with the steering: half a second of travel long, at most 15 m. New
  `[forward]` settings `line_time_s` and `max_line_m`; `line_time_s = 0`
  keeps square dots.

**Changed**
- **Forward dots are visible from the cab.** They now sit at least 14 m
  ahead (was 6 m), so they clear a long hood such as the W900's, and are
  0.5 m squares (was 0.12 m), so they still read as dots at the shallow
  viewing angle from the driver's seat.

**Upgrading**
- From 0.2.0: update the plugin only. The mod is unchanged, so the Workshop
  item stays at 0.2.0. From 0.1.0: update the mod as well.
- A settings file written by 0.2.0 keeps the old values. Set
  `min_distance_m = 14` and `dot_size_m = 0.5` under `[forward]`, or delete
  the file to get a fresh copy.

## 0.2.0

**Renamed** from *Reverse Overlay - Guide Lines - ATS* to
**Backing & Lane Prediction - ATS**. The Workshop item, the plugin file
(`ats_reverse_overlay.dll`) and the settings, log and model paths are
unchanged, so updating needs no clean-up.

**New**
- **Forward dots for lane position.** In any forward gear, two square dots
  appear on the road where the truck's front corners will be about 1.5 s from
  now: red for the front-left corner, green for the front-right. They are at
  least 6 m ahead when slow or stopped. Steering is smoothed so the dots stay
  steady at speed. Trailers are ignored.
- **Ctrl+Shift+F9 cycles what is shown:** forward dots only → reverse lines
  only → both → nothing. The choice is saved to
  `Documents\American Truck Simulator\ats_reverse_overlay.mode` and
  restored on the next start. The first start is on *both*.
- **`[forward]` settings:** `lookahead_s`, `min_distance_m`,
  `max_distance_m`, `dot_size_m`, `dot_height_m`, `steering_smoothing_s`.
  All of them apply while you drive.

**Removed**
- The optional top-down panel and its `[overlay]` settings. An `[overlay]`
  section left in an older settings file is ignored. The plugin no longer
  hooks DirectX or ships Dear ImGui.

**Upgrading**
- Update both the plugin and the mod: the plugin needs the new dot models
  (`/model/rto_guides/dot_red.pmd`, `dot_green.pmd`).
- Your settings file is kept. The new `[forward]` settings use their defaults
  until you add them. Delete the file to get a fresh commented copy.

## 0.1.0

- First release: in-world reverse guide lines for the truck and up to ten
  trailers, red / yellow / green by distance, visible in every camera and the
  mirrors. Optional top-down panel.
