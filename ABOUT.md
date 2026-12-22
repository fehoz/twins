# twins
twins scans a folder tree, shows which files are byte-for-byte identical, and moves spare copies to a trash folder instead of deleting them.

## Why this exists

Photo folders, download directories and old backups all grow copies of the same file. Most cleaners either want an account, a subscription or a nervous trust fall: select, press a red button, hope. twins takes the opposite stance. It finds identical files, shows you exactly where they live, and when you act on them it moves files into a holding folder you can browse like any other. If you made a mistake, drag the file back.

## How a scan works

1. You choose a folder. Scanning starts straight away and runs in a background thread, so the window stays responsive.
2. Every regular file below that folder is listed. Symbolic links and empty files are skipped.
3. Files are grouped by size. A file with a unique size cannot have a twin, so it is never read.
4. Files that share a size are hashed with SHA-256, in one-megabyte reads so large videos do not eat your memory.
5. Files sharing both size and hash are shown as a group. Biggest wasted space comes first.

Matching by content hash means names, dates and locations are irrelevant. A file called `final_v2.docx` and another called `IMG_0042 copy.docx` are twins if their bytes are the same.

## The window

The main area is a tree. Each top-level row is a group: it shows the number of copies, the first twelve characters of the hash, and the size of one copy. Expand it to see the full path of each member.

Along the top:

- **Choose folder** picks the root and begins scanning.
- **Scan** repeats the scan of the current folder.
- **Stop** cancels a running scan.
- **Select extras** selects every file except the first in each group.
- **Reveal** opens the system file manager at the chosen file.
- **Move selected to trash folder** relocates the highlighted files.

Click while holding Ctrl or Shift to build a multi-selection. Group rows themselves are ignored when moving.

## The trash folder

Nothing is ever deleted. Files go to a time-stamped subfolder of the app's own trash directory, for example `20261217-141500`. Inside it you will find the moved files plus `origins.json`, which maps each new location back to where the file came from. If two files in a batch share a name, the second becomes `name (1).ext`.

To get a file back, copy it to its original location. To free space for real, delete that folder yourself with the tools you already trust.

There is one guard rail: twins refuses to move every member of a group in a single action. At least one copy always stays put.

## A worked session

Say your Downloads folder has grown to forty gigabytes. Press Choose folder, pick it, and wait while the status line counts through the hashing. When it finishes, the biggest group is on top: perhaps a four-gigabyte installer downloaded three times. Expand the group, confirm the paths, press Select extras, and then Move selected to trash folder. The status line reports the batch folder it used. Open that folder in your file manager, look it over, and delete it when you are satisfied.

## Install

```
python3 app.py
```

Alternatively fetch `twins.pyz` from the Releases page and run `python3 twins.pyz`.

What twins asks of your system: a Python 3.8+ interpreter with Tk, and enough permission to read the folders you scan and write to your config directory. Distributions that ship Tk as a separate `python3-tk` package need it installed first.

## Keyboard

| Keys | Does |
|------|------|
| Ctrl+O | Choose a folder |
| Ctrl+R | Reveal the first selected file |
| Delete | Move selected files to the trash folder |

## Where things are stored

- Linux and macOS: `~/.config/twins/trash/`
- Windows: `%APPDATA%\twins\trash\`

The trash lives under your home area, which may be on a different disk from the files. Moving across disks copies the data, so it is slower and temporarily uses space on the destination. Check free space before moving a large batch.

## What it cannot do

- It compares exact bytes only. Two photos that look the same but were saved at different quality are not twins.
- It does not detect similar images or near-duplicate documents.
- Reveal on Linux opens the containing folder through `xdg-open`, since there is no standard way to highlight a single file. If no handler exists the status line says so.
- Hard links to the same file appear as separate twins, though moving one frees no space.
- Scanning a folder with hundreds of thousands of files takes a while and the tree can become sluggish.
- Files that vanish or are unreadable during the scan are quietly skipped.

## Frequently asked

**Is it safe to point at my whole home folder?** It will work, but you will see twins inside application data, caches and project dependencies that you should not touch. Scan narrower folders such as Pictures or Downloads.

**Which copy should I keep?** The listing is alphabetical by full path. Select extras keeps the first of those, which is a convenient default and no more than that. Always check the paths yourself.

**Why SHA-256 and not something faster?** It is in the standard library, collisions are not a practical concern, and disk speed, not hashing, is usually the bottleneck.

## Roadmap

- Ignore-list for folders such as `.git` and `node_modules`.
- Optional byte-for-byte confirmation before moving.
- A restore button driven by `origins.json`.

## License

MIT.
