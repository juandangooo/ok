# Neon Tokyo

A look for Claude Code in the desktop and mobile apps: night-indigo surfaces, cool white text, a hot pink accent and cyan highlights, with messages on dark glass tiles. Behind the conversation is a pixel-art Tokyo night in the rain: towers covered in lit windows, flickering vertical neon signs, a rooftop billboard with scrolling lights, an airship with a colour-changing ad, traffic on an elevated expressway, and neon reflected in the wet street. The middle of the picture is kept to sky and a far skyline, so the conversation stays readable.

![Neon Tokyo](preview.png)

- The animated wallpaper goes up in every new session, and again whenever the desktop or mobile app connects.
- `/neon-still` stops the motion; `/neon` brings the rain back. The choice is remembered for the session.
- On the phone the picture is cropped to the right-hand towers, so the neon signs fill the screen.
- The terminal draws no wallpaper or theme colours.

Last Horizon refuses theme changes from other plugins, so turn Last Horizon off to use Neon Tokyo.

## Install

At the prompt of a Claude Code session:

```
/plugin install neon-tokyo --marketplace juandangooo/ok
```

From a shell:

```
claude plugin install neon-tokyo --marketplace juandangooo/ok
```

## Change the picture

The wallpaper is drawn by `scripts/build-scene.mjs`, which writes `hooks/scene.ts`. Edit the script, then run:

```
node plugins/neon-tokyo/scripts/build-scene.mjs
claude plugin test plugins/neon-tokyo
```

The script stops if the picture goes over the app's 100,000-character backdrop limit.
