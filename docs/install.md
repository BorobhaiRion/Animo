# Install Manim-Claw

**First time?** The [guide for beginners](beginners-guide.md) shows every click, with pictures.

You don't need to know anything about programming. It takes about 15 minutes, and most of it is waiting for downloads.

## What you need

| | Needed | Better |
|---|---|---|
| Windows | 11 (10 is not tested) | 11 |
| Memory | 8 GB (not tested yet) | 16 GB |
| Free disk space | 6 GB | 12 GB, for the optional extras |
| Internet | Only for the installation | |

To look it up: open **Settings**, then **System**, then **About**. "Installed RAM" is the memory.

You need no account, no administrator rights and no other program.

## Install it

**1. Download.** Open [Releases](https://github.com/BorobhaiRion/Animo/releases) and click the file that starts with
`Manim-Claw-Setup`. If there is none yet, use the ZIP file, see [below](#without-the-setup-program).

**2. Install.** Open the file and click **Install**. Windows may warn you first, see below. It takes a few minutes. Then click **Open Manim-Claw**.

**3. Get the AI.** Click **Download** in the app. This is the largest part, 3.4 GB. You can stop it and continue later.

**4. Make a video.** Type an idea, such as "How does a rainbow form?", and press Enter. A video takes 2 to 5 minutes on a normal
laptop. The PC works hard during that time, so the fan may get loud.

From now on, the app also works without internet. You find it in the Start menu and on the desktop.

To speak instead of typing, click the microphone in the message box. The first time, it gets a download of 200 MB, and Windows or the window may ask whether the
microphone is allowed.

Tell the app what you think with the thumbs under a video. It then avoids wrong pictures and follows the videos you liked.

Under each video, the menu with the three dots has more: subtitles, other qualities up to 4K, and the source code of the video.

## If Windows shows a warning

Manim-Claw is new and not signed, because a certificate costs money. So Windows doesn't know it yet.

| You see | Do this |
|---|---|
| "The publisher could not be verified" | Click **Run** |
| "Windows protected your PC" | Click **More info**, then **Run anyway** |
| Smart App Control blocks it, without a way to continue | Right-click the file you downloaded, choose **Properties**, tick **Unblock** and click **OK**. Then open it again. If that does not help, the app cannot run on this PC yet |

Only do this with a file you downloaded from the address above.

## If something doesn't work

| Problem | Solution |
|---|---|
| "Not everything could be loaded" | Check the internet connection and the disk space, then click **Try again**. It continues where it stopped |
| "This file needs the others that came with it" | You opened it inside the ZIP. Unpack it first |
| "The setup could not finish" | Check the internet connection and the disk space, then double-click again. It continues where it stopped |
| "This folder is too deep inside other folders" | Move the folder, for example into Documents |
| The AI doesn't start, or "Close other programs" | The memory is full. Close the browser and large programs, then press **Try again** |
| A video is wrong or looks odd | Press **Try again**, or write what to change. The AI is small and makes mistakes |
| Something else | [Tell us](https://github.com/BorobhaiRion/Animo/issues). The newest files in `.runtime\logs` help us. Look into them before you share them |

## Is it safe?

- Your ideas, pictures and videos stay on your PC. The app only goes online when you download something.
- Code that the AI writes runs in a Windows sandbox. There it cannot open your files, use the internet or start programs.
- The app is only in its own folder, usually `AppData\Local\Programs\Manim-Claw`. It needs no administrator rights.
- The AI can get facts wrong. Watch a video before you share it.

## Update

Close the app, download the new setup program and open it. The AI, your settings and your videos stay.

## Remove

Open the Windows settings, then **Apps**, then **Installed apps**. Find Manim-Claw and choose **Uninstall**. This also removes the AI and what the app has learned. Your videos stay in `Documents\Manim-Claw`, or where you put them. Windows also keeps
a tiny entry for the sandbox, which does nothing.

## Without the setup program

1. Download [this ZIP](https://github.com/BorobhaiRion/Animo/archive/refs/heads/main.zip). Right-click it and choose **Extract All**, then **Extract**.
2. Move the new folder to where it should stay, for example into Documents, but not into a folder that OneDrive copies to the internet.
3. Open the folder and double-click **Manim-Claw**. A black window shows what is happening. Leave it open. The app opens by itself.

To update, unpack the new version and move the folder `.runtime` from the old folder into the new one. To remove it, delete the folder.
