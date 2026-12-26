<p align="center"><img src="docs/images/logo.png" width="240" alt="AddonRing logo"></p>

<h1 align="center">AddonRing</h1>

<p align="center">for Blender<br><b><i>One plugin to rule them all.</i></b></p>

<p align="center"><b>English</b> · <a href="README.fr.md">Français</a></p>

**Stop losing hours every time Blender or a plugin is updated.** AddonRing
keeps your plugins and Blender itself up to date from one panel, inside Blender.
The more plugins you use, the more time you save.

**It works with [Superhive](https://superhivemarket.com)** (formerly Blender
Market), the shop for Blender plugins: connect your account, and your purchases
come to you. **It also works without an account**, with the plugins you download
yourself.

**It also updates Blender itself, in a few clicks, only when Blender is [portable](#why-a-portable-blender)**,
on Linux. If Blender was installed by your system (its software center, Snap, Flatpak), by Steam or by the
Microsoft Store, the plugins can still be managed here, but its two update
buttons refuse to touch Blender: update it where you installed it.

![The AddonRing panel](docs/images/panel.png)

## Why a portable Blender?

AddonRing is made for a **portable** Blender, so here is the idea first.

**A normal Blender** is in two places: the program on one side, and on the other your
plugins and settings, in a hidden folder of your system.

**A portable Blender** is a single folder with everything inside: the program, your
plugins and your settings. Nothing is installed in your system: you open the folder and
start Blender. It is the same Blender, with the same functions; only the place where it
keeps its things changes.

```
Normal Blender                     Portable Blender
  the program      -> somewhere      blender-5.3/
  your plugins     -> hidden folder    ├── the program
  your settings    -> hidden folder    └── portable/  <- your plugins and settings
```

To make one, you only create an empty folder named `portable` in the Blender folder.

### Advantages

- Everything is in one folder: the program, your plugins, your settings. To save or move
  your whole Blender, copy that folder.
- Several Blenders can live side by side without mixing their settings: you can try a new
  one and keep the old one for your current projects.
- Nothing is spread over your system: to remove a Blender, delete its folder.

### Drawbacks

- Your system does not update it for you.
- No icon is added to your applications menu.
- Each version takes its own space on the disk, with its own copy of the plugins.
- A new version starts empty: you have to bring your plugins and settings over yourself.
- The folder holds your private settings, including your Superhive key: never share it.

### The big advantage with AddonRing

It does the tedious part for you:

- **For a small update** (5.3.1 to 5.3.2), it replaces Blender in the same folder, after
  making a backup. Your plugins and settings do not move.
- **For a new version** (5.3 to 5.4), it creates **a new folder** and copies all your
  plugins and settings into it. It also creates the launcher, with the icon you chose. Your
  **old Blender stays intact** in its own folder: if a plugin no longer works, open the old
  one and carry on working.

This difference matters a lot: see [Minor and major updates](#minor-and-major-updates).

What stays up to you: adding the launcher to your menu (one line to copy, given below),
the space on the disk, and deleting the old Blenders you no longer need.

**Ready?** Every step is explained in [1. Make Blender portable](#1-make-blender-portable).

## Minor and major updates

AddonRing shows two kinds of Blender updates, **Minor** and **Major**, and does not treat
them the same way. Look at which number changes:

| | Minor | Major |
|---|---|---|
| **What changes** | The **last** number | The **middle** number (or the first) |
| **Examples** | 4.1.1 to 4.1.2, 5.3.1 to 5.3.2 | 4.3 to 4.4, 5.3 to 5.4 |
| **What Blender brings** | Mostly bug fixes | New functions, and changes inside Blender |
| **Risk for your plugins** | Low | **Higher: some plugins may stop working** |
| **What AddonRing does** | Makes a backup, then replaces Blender **in the same folder** | Creates **a new folder** next to the old one, and copies your plugins and settings into it |
| **Your old Blender** | Kept as a backup archive | **Kept as it is, ready to use** |

**"Major" is only our word to tell them apart.** Going from 4.3 to 4.4 is not a real major
version of Blender: a real one is going from Blender 3 to Blender 4. But plugins can already
break between 4.3 and 4.4, so AddonRing takes the same care: a new folder, and the old
Blender is kept. For a real major version (5 to 6, for example), it works in the same way.

*(The 4.x numbers are only there to explain: AddonRing needs Blender 5.2 LTS or newer.)*

**Minor update, step by step.** AddonRing downloads the new version, checks it, and
saves the current one in an archive in the `old` folder. Once you close Blender, the program
is replaced and opens again. If the new version does not start, the previous one is put back.

- The archive holds **the program and your Blender preferences**.
- It does **not** hold your plugins: they stay where they are, in `portable`, which is not
  touched.
- To go back later, extract the archive by hand. When everything works, you can delete it.

**Major update, step by step.** AddonRing creates `blender-5.4` next to `blender-5.3`,
copies your whole `portable` folder into it, and creates the launcher. Nothing is changed in
`blender-5.3`.

- Open the new one and look at the list: plugins that do not accept this version are in
  **red**. A plugin that is not red can still have a problem: test the ones you need.
- As long as a plugin you need does not work, keep working in the old Blender.
- From then on, the two are separate: a plugin or a setting changed in one does not change
  in the other.
- When you no longer need the old one, delete its folder yourself. AddonRing never does.

## Is it for you?

**Yes**, if you use Blender on Linux with many plugins, bought on Superhive or
downloaded anywhere else. Beyond about ten plugins that get regular updates, it
is really worth it: that is where doing it by hand eats up your time.

**No**, if you use no plugins, or only two or three that you update now and then:
doing it by hand is quick enough. No either if you are on Windows or macOS and do not want to
adapt it yourself (it is only tested on Linux), or if you need support: it is
[provided as is](#please-read-first-provided-as-is).

## Two ways to use it

| | With a Superhive account | Without an account |
|---|---|---|
| **How** | Paste your [API key](#3-get-your-superhive-api-key) once, then press **Refresh** | Drop the plugin `.zip` files you downloaded, from any shop or site, into your `hub` folder: they show up at the next start of Blender, or at once with **Refresh** |
| **New versions** | **Refresh** finds them | You download them yourself and drop them in the hub |
| **Compare, install, update, go back to an older version** | Yes | Yes |
| **Update Blender with your plugins** | Yes | Yes |

You can mix both. See [Add plugins by hand](#add-plugins-by-hand).

## Why AddonRing?

**Without it**, a new Blender means the same chores again: download it, set it up,
reinstall your plugins one by one, go back to the shop to find the right file,
check which ones still work, and hope nothing was forgotten. Then start over at
the next version.

**With it**, that work is a few clicks:

- **See everything at a glance.** One list shows each plugin, its installed
  version, the best version you own for this Blender, and a colour: up to date,
  update available, not compatible.
- **Move to a new Blender with everything in place.** A new version (5.3 to 5.4) is
  installed next to the current one, with a copy of your plugins and
  preferences. Your current Blender is not touched: you can always go back to it.
- **Update Blender in one click.** Download, check, backup and replacement are
  done for you; the previous version comes back if the new one does not start.
- **Install the right version of a plugin**, or return to an older one, without
  searching your downloads: every version stays in your own library, the *hub*.
- **Get your Superhive purchases without the website.** AddonRing lists
  what you own and downloads only what you choose. *(Needs a Superhive account;
  everything else works without one.)*
- **Try a plugin its author has not updated yet**, and undo it in one click.

Nothing is downloaded, installed or replaced without your confirmation.

## Please read first: provided as is

- **This plugin was coded with an AI**. The ideas, the choices and the trials in
  Blender are the author's; the code was written by the AI.
- **Tested on Linux only.** On Windows and macOS you use it at your own risk:
  the best way is to make your own **fork** and adapt it to your system.
- **No maintenance and no support.** This is a personal plugin, shared as it
  is. Issues and feature requests are not handled.
- **Your comments are welcome** in the [**Discussions**](https://github.com/gwen-mkd/AddonRing/discussions) tab of the GitHub page, without any
  promise of an answer or of help.
- **You want to take part**, or make it work on Windows or macOS? See
  [Contribute or take over](#contribute-or-take-over).
- **Want to change or add something? Make a fork.** The license (GPL-3.0 or
  later) allows it: a version you share must stay under the same license.
- **No warranty**, as stated in the [license](LICENSE). Keep your own backups.
- **Blender installs the plugins, not AddonRing.** See
  [A plugin does not work](#a-plugin-does-not-work).

<img src="docs/images/logo-small.png" width="22" alt=""> **Contents:** [What you need](#what-you-need) ·
[A few words](#a-few-words-first) ·
[**Why a portable Blender?**](#why-a-portable-blender) ·
[**Minor and major updates**](#minor-and-major-updates) ·
[1. Portable Blender](#1-make-blender-portable) ·
[2. Install AddonRing](#2-install-addonring) ·
[3. Superhive API key](#3-get-your-superhive-api-key) ·
[4. Everyday use](#4-everyday-use) · [Settings](#settings) ·
[Problems](#problems) · [Contribute](#contribute-or-take-over) ·
[Reference](#reference)

## What you need

- Blender 5.2 LTS or newer. Tested on 5.2.6 and 5.3.1.
- A Superhive account, only to download your purchases.
- **Linux** and a **portable** Blender (step 1) for the two Blender update
  buttons. They do not work on Windows and macOS, and the rest is not tested
  there.

## A few words first

You do not need to know Blender well to follow this guide. If you get stuck, you can
also give this whole page to an AI assistant and ask it to guide you: every step is
written here. Just never give it your API key.

These words come back often:

| Word | Meaning |
|---|---|
| **Plugin** (or *add-on*, *extension*) | A small program that adds functions to Blender. You usually download it as a `.zip` file. |
| **Hub** | A plain folder on your computer where AddonRing keeps your plugin `.zip` files. |
| **Panel** | The AddonRing window inside Blender, with all its buttons. |
| **Preferences** | Blender's settings window: menu **Edit**, at the top left, then **Preferences...** |
| **Minor update** | Only the last number changes: 5.3.1 to 5.3.2. |
| **Major update** | The middle number changes: 5.3 to 5.4. [More about it](#minor-and-major-updates). |
| **Launcher** | The icon you click to start a program. |

## 1. Make Blender portable

The principle is explained in [Why a portable Blender?](#why-a-portable-blender)

All it takes is **one empty folder named `portable`, inside the Blender folder**.

**Download Blender**

1. Go to <https://www.blender.org/download/> and download the **Linux** version. You
   get a file whose name ends with `.tar.xz`, usually in your downloads folder. Do
   not install Blender from your system's software store: that version cannot be
   made portable this way.

**Put it where you want to keep it**

2. In your home folder, create a folder named `Blender`: right-click in an empty
   area, then **New Folder** (or *Create Folder*).
3. Go back to the downloaded file, right-click it and choose **Extract Here**. You
   get a folder with a long name, such as `blender-5.3.1-linux-x64`.
4. Move this folder into your `Blender` folder: cut and paste it, or drag it there.
5. Rename it `blender-5.3` (right-click, **Rename**). Shorter, and AddonRing uses
   the same kind of name for the next versions.

**Create the `portable` folder**

6. Open the `blender-5.3` folder. You see many files, one of them named `blender`:
   you are in the right place.
7. Right here, next to the `blender` file, create a new folder and name it exactly
   `portable`: all lowercase, no space. Leave it empty.

You should have this:

```
Blender/                   <- the folder you made in step 2
└── blender-5.3/           <- the Blender folder
    ├── blender            <- the program
    ├── blender-launcher   <- the file to double-click
    ├── portable/          <- the empty folder you just created
    └── ... many other files, do not touch them
```

The folder now looks like this: **1** is the folder you just created, **2** is the file that
starts Blender (your icons may look different).

![The Blender folder with the portable folder inside](docs/images/portable-folder.png)

**Start Blender**

8. Double-click `blender-launcher`. If a window asks what to do, choose **Run**.
9. Check that it worked: in Blender, open the Preferences: click **Edit** at the top left
   (**1**), then **Preferences...** (**2**).

![Edit menu, then Preferences](docs/images/edit-menu.png)

10. In this window, click **Save
   Preferences** at the bottom left (in the menu with three lines if you do not see
   it), then look in the `portable` folder: it is no longer empty.

> **You already use Blender and want to keep your settings and plugins?** Create
> `portable` as above, but before starting Blender, copy your old settings into it.
> They are in a hidden folder of your home folder: press **Ctrl+H** in the file
> manager to show hidden files, then open `.config`, `blender` and the number of
> your version (`5.3`). Copy **what is inside** that folder and paste it in
> `portable`. Blender must be closed.

> **Windows and macOS** (not tested with AddonRing): on Windows, download the
> `.zip` version and create `portable` next to `blender.exe`. On macOS, it goes in
> `Blender.app/Contents/Resources/`.

## 2. Install AddonRing

**Create the hub folder**

1. In your `Blender` folder, next to `blender-5.3` (not inside it), create an empty
   folder named `hub`. Your plugins will be kept there.

**Install the plugin**

2. On the GitHub page, open [**Releases**](https://github.com/gwen-mkd/AddonRing/releases) and download the file `addonring-x.y.z.zip` (`x.y.z` is the
   version number), not *Source code*. **Do not extract it**: Blender reads the `.zip` itself.
3. In Blender, open **Edit > Preferences...** and click **Get Extensions** on the left
   (**1**). If Blender offers **Allow Online Access**, click it: step 6 is then already done.
4. Click the small **down arrow at the top right** of that window (**2**), then **Install
   from Disk...** (**3**).

![Get Extensions, the arrow, then Install from Disk](docs/images/install-from-disk.png)

5. A file window opens. Find the `.zip`, click it once. If a **Repository** choice
   shows, keep **User Default**. Then click **Install from Disk**.
6. Still in the Preferences, click **System** on the left (**1**) and tick **Allow Online
   Access** (**2**), in the *Network* part. Without it, AddonRing cannot look for updates nor
   download anything.

![System, then Allow Online Access](docs/images/online-access.png)

**Open the panel**

7. Close the Preferences. Put the mouse over the large 3D view (where you see a cube)
   and press the **N** key. A side panel opens on the right.
8. On the edge of this panel, names are written vertically (*Item*, *Tool*, *View*).
   Click **AddonRing** (**1**).
9. The panel is narrow at first: put the mouse on its left edge (**2**) and drag to widen it.

![The AddonRing tab and the edge to drag](docs/images/open-panel.png)

If the panel says "Hub folder not found", click **Choose hub folder** and show it the
`hub` folder from step 1.

## 3. Get your Superhive API key

*You do not buy on Superhive? Skip this step and go to
[Add plugins by hand](#add-plugins-by-hand).*

An **API key** is a long code, like a password, that lets AddonRing see the list of
your purchases and download them for you. You only do this once.

**On the Superhive site**

1. Open <https://superhivemarket.com> in your web browser and log in with the account
   you used to buy your plugins.
2. Click your **avatar** (your round picture, at the top right), then **Settings**.
3. In the settings page, click **API Tokens**. A *token* is just another word for the
   key.
4. Click **Generate New Token**. If the site asks for a name, type `AddonRing`: it
   only helps you to recognise it.
5. A long code appears. **Copy it now**, all of it: the site shows it only once. If you
   miss it, no problem: generate a new one.

**In Blender**

6. Open **Edit > Preferences...** and click **Add-ons** on the left (**1**).
7. In the search field at the top, type `AddonRing` (**2**). Click the small arrow in front
   of its name (**3**) to open its settings.

![Add-ons, the search field and the small arrow](docs/images/find-settings.png)

   Shortcut: while no key is set, the AddonRing panel shows a line with an **Open preferences**
   button (**1** below) that takes you straight there. You do not use Superhive? Leave this line,
   everything else works without a key.

![The line shown while no key is set](docs/images/no-key.png)

8. Click in the **Superhive API key** field (**1** below), press **Ctrl+V** to paste the code, then
   **Enter**. You see stars instead of the code: this is normal, it is hidden.

![The API key field in the preferences](docs/images/api-key.png)

9. Click **Save Preferences** at the bottom left (**2** above). If you do not see it, click the menu
   with three lines at the same place. Otherwise Blender may forget the key.

**Check that it works**

10. Close the Preferences and click **Refresh** in the AddonRing panel. After a moment, your
    purchases show up in the list. Nothing is downloaded.

**Keep this key private: it opens the door to your purchases.**

- Never put it in a screenshot, a message, a bug report or a public site.
- Blender saves it in a file named `userpref.blend`, in `portable/config/`, **without
  protecting it**. Never give that file nor your `portable` folder to anyone. The
  backup archives made before a small Blender update contain it too.
- Someone may have seen it? Go back to the same Superhive page, delete the key and
  generate a new one.

## 4. Everyday use

Everything happens in the AddonRing panel (**N** key, **AddonRing** tab). There is **one
list**, with one line per plugin or product, and **one button per line** that does what is
useful: Download, Install or Update.

Each line shows:

| Column | Meaning |
|---|---|
| **Name** | The plugin or product. The small coloured square tells its state (see below). |
| **Type** | Plugin, Assets, Documentation, Course, Video, or a label of your own. |
| **Installed** | The version in this Blender, or a dash when it is not installed. |
| **Available** | The best version for this Blender and your system. *Superhive* means you own it but have not downloaded it yet; *in hub* means the file is on your disk. |
| *Button* | **Download** (into your hub), then **Install** or **Update** (into Blender). When there is nothing to do, a word says why (*Up to date*...). |
| *Folder* | Opens the folder of the product in your hub. Greyed when the hub has nothing of it. |

When the panel is narrow, Type and Installed move below the list, under **Selected item**:
widen the panel to see all the columns.

**What the colours mean**

- **Green**: up to date.
- **Orange**: a newer version is available.
- **Red**: not made for this version of Blender.
- **Blue**: a file kept on your disk that is not a plugin (models, textures, documents).
- **Purple**: installed from an online repository of Blender, such as its official site.
- **Grey**: not installed, or nothing to compare.

### See what is new

1. Click **Refresh** (**1**). AddonRing reads your hub folder, then your purchases on
   Superhive if you gave it your key. **It downloads nothing.**

![The Refresh button](docs/images/refresh.png)

2. A bar shows the progress. You can keep working, or click **Cancel** (**1**).

![The progress bar and Cancel](docs/images/progress.png)

The plugins you have installed are read first, and the list fills up during the reading: you see
your updates early. At the end, a line tells how long it took. If you cancel, what was already
read is kept.

With many purchases it takes about a minute, sometimes more: Superhive asks programs not to go
too fast, and AddonRing obeys. Superhive is only read when you click. Just after Blender
opens, only the hub folder is read by itself.

The date of the *Last update on Superhive* of a product is not read by **Refresh**, to keep it
short. Click the line, then **Refresh** beside **Last update**: the date and the new versions of this product are read.

The result of your last action is shown at the top, next to the *AddonRing* title. A long message
or a problem is shown in full under **Refresh**.

### Install or update a plugin

It takes one or two clicks, depending on where the file is:

1. The button says **Download** (**1**): the version is on Superhive but not on your disk yet.
   Click it: the file is saved in your hub. **Nothing is installed yet.**
2. The button then says **Install**, or **Update** when an older version is installed (**1** in the
   second picture). Click it and confirm: the plugin goes into Blender.

![Download, the arrow, and an older version](docs/images/update-plugin.png)

![Once downloaded, the button says Update](docs/images/update-ready.png)

A window always tells what will be installed:

![Confirmation before an install](docs/images/update-dialog.png)

So you can also keep a version in your hub without installing it: just stop after the first step.

> **The golden rule: after many changes, save your work, close Blender and open it again.**
> From experience, there are often problems when you do not, and sometimes a single update is enough to
> cause one. This is true for the present versions of Blender (5.2 and 5.3); a future one may not need it
> any more. AddonRing never restarts Blender by itself.

**To choose another version**, click the small arrow in front of the name (**2**). All its versions
appear, newest first, each with its own button: **Install** for those in your hub (**3**), even an
old one, **Download** for the others.

**Linux, macOS, Windows?** Some plugins have one file per system: AddonRing proposes the one for
yours. The files for the other systems stay visible under the arrow, with the name of their
system. You can **Download** them into your hub, for another computer for example, but they have
no Install button here. Other plugins have a single file that works on all three: it then reads
*Linux, macOS, Windows*, and there is nothing to choose.

A **warning sign** in the *Available* column means
that a newer version exists but does not fit your Blender: click the line to read which one.
**Choose...** on the button means that the product holds several plugins: click it to see
them.

### Remove a plugin

1. Click the small arrow in front of its name.
2. On the line of the installed version, click **Uninstall** (**1**).

![Uninstall and the folder of the installed plugin](docs/images/uninstall.png)

3. A window asks you to confirm. **Uninstall** removes the plugin from Blender, **Cancel** changes
   nothing.

![Confirmation before removing a plugin](docs/images/uninstall-dialog.png)

The plugin is removed from Blender only: **its file stays in the hub**, so you can install it
again. If the hub has no file of this version, the window says so before you confirm.

The folder icon on the same line (**2**) opens the folder where Blender installed the plugin. The
one on the main line opens its folder in your hub, where the `.zip` files are.

### Find a line

Type a word in **Search**, or choose a type or a category in the two lists below it.

**Show updates** (**1**) shows only the plugins that have an update to do; the number says how many. It
works together with the other filters. Click it again to see the whole list.

![Only the updates](docs/images/updates-only.png)

**Update All** (**2**) is always there. It updates every installed plugin that has an update to do in the
boxes you ticked in **Repositories**, whatever you typed in **Search** or chose in the lists. It is grey
when there is nothing to do:

1. A window first lists all the plugins that will be updated, even if there is only one: the present
   version, the new one and where it comes from. Scroll if the list is long. Nothing starts before you
   click **Update All** in it, and **Cancel** changes nothing.

![The list to review before Update All](docs/images/update-all.png)

2. The files that are only on Superhive go into your hub, then the plugins are installed one after the
   other. **Cancel** stops before the next one.
3. The result says what was updated. If one fails, the others go on, and the reason is shown.

Only installed plugins are in it, never an ignored one, nor a version that is not made for your Blender.
A plugin you turned off in Blender is updated and stays off.

Then think of the **golden rule**: save your work, close Blender and open it again (see *Install or
update a plugin*).

### Change the type of a line

AddonRing guesses the type of each product. If it is wrong, click the type (**1**) and choose
another one.

![The Type menu](docs/images/type-menu.png)

- Only a **Plugin** can be installed. Every other type is download only.
- **+ New label...** creates a type of your own, for example *Presets*.

No file is moved or deleted when you change a type.

### Hide what you do not need

In the same menu, **Ignore** (**2** above) hides the line, and Superhive is no longer read for it.
The same **Ignore** button is in **Selected item**, beside **Download files...**.
Its type does not change: an ignored course is still a course.

To bring it back, tick **Show ignored** above the list (**1**): an orange icon says so, and the list then shows **only** the
ignored lines. Open the menu of the line and choose **Stop ignoring** (**2**). Untick **Show
ignored** to go back to the normal list.

![Show ignored, then Stop ignoring](docs/images/show-ignored.png)

### Choose which repositories you see

At first, the list shows your hub and Superhive only. To sort the other plugins of your Blender too,
open **Repositories** (**1**) and tick what you want to see. The number is how many plugins there are.

![The Repositories menu](docs/images/repositories.png)

| Box | What it shows |
|---|---|
| **AddonRing** | Everything in your hub, wherever it comes from: your Superhive purchases, the `.zip` files you added by hand, and the plugins you installed by hand (**Not in hub**) |
| **extensions.blender.org** | The plugins installed from the official site of Blender |
| Your other repositories | One box each, with the name it has in Blender |
| **Same author as AddonRing** | AddonRing itself. If you use a development repository, it is under the name of that one |
| **Built into Blender** | The add-ons that come with Blender and that you turned on, without its imports, exports and internal tools |

![With two more boxes ticked](docs/images/repositories-list.png)

These plugins get a category like the others. Most have no button: a word tells you who takes care of
them, for example **Built-in**.

The plugins of an **online repository** (extensions.blender.org or another one) can be updated here. Once
its box is ticked, **Refresh** also asks Blender what is new there, and **Update** appears on the line. You
confirm, then Blender itself downloads and installs the new version. Nothing is updated by itself, and
these plugins are not copied into your hub. This needs **Allow Online Access** in Blender.

- **These boxes only change the list.** AddonRing never turns a repository of Blender on or off, which
  would turn off its plugins.
- **To add or remove a repository**, click **Manage repositories...** (**2**): the preferences of Blender open
  on **Get Extensions**. Open the **Repositories** menu at the top right of that page, add yours with **+**,
  then click **Refresh** in AddonRing: its box appears in the menu.
- An update is never hidden without a word: a plugin that is also in your hub stays with the hub, and if
  you untick **AddonRing**, a line tells you how many updates are waiting.
- You search for a plugin and its box is not ticked? A line says **1 more in Repositories**.

### Download what is not a plugin

For textures, courses, documentation, older versions...

1. Click **Download** on the line (**1**). For a plugin, click its line, then **Download
   files...** under *Selected item* (**2**): some come with extra files.

![The two Download buttons](docs/images/download-files.png)

   The number in the button only counts the files of this product that are not on your disk, often
   older versions. You do not have to get them.

2. Tick the files you want (**1**), newest version at the top. Look at the total size below the
   list: some files are very large. *Downloaded* marks those you already have. The small arrow
   under the list opens a search field.
3. Click **Download** (**2**). Nothing is downloaded before that, and nothing is installed.

![The list of files of the product](docs/images/download-files-list.png)

The window tells where the files will go. You have nothing to choose:

- into the folder of the product, in your hub;
- **courses and videos** are too heavy for the hub: they go to the **Courses folder** of the
  [settings](#settings), also with one folder per product.

The folder is created if needed, and an existing file is never overwritten. The folder icon at the
end of the line then opens it.

### Add plugins by hand

For plugins you downloaded yourself, from any site:

1. In the panel, click **Open hub folder** (**1** below): your file manager opens the `hub` folder.
2. Copy the plugin's `.zip` file into it. **Do not extract it.** You can make a
   sub-folder for each plugin to keep things tidy, but you do not have to.
3. Back in Blender, click **Refresh** (**2**). (Otherwise, it shows up the next time Blender
   starts.)
4. Click **Install** on its line.

![Open hub folder and Refresh](docs/images/hub-folder.png)

**To update it later**, put the new `.zip` next to the old one and click **Refresh**: the
line turns orange and its button becomes **Update**. The name of the file does not matter,
AddonRing reads the version inside.

Two limits: a `.zip` placed deeper than one sub-folder is not seen, and a plugin made of
a single `.py` file is not recognised (use **Install from Disk...** in Blender, as in
step 2).

### Sort your plugins by category

Click an installed plugin, then its categories under **Selected item**. A plugin can have
several. The list above the lines then shows only one category.

The gear button opens the list of your categories: type a name and click **Add** for a new one, or
use the trash to delete one.

![The list of the categories](docs/images/categories.png)

The icon is also shown before the name of the plugin in the list. With several categories, it is the icon of the
first one that has one. In a very narrow panel, it only shows in **Selected item**.

The pencil (**1**) changes the name of a category and its icon. Its plugins stay in it. The window
shows the usual icons. **All icons** shows every icon of Blender, page by page. You can also type an
English word in **Search**, such as *bone* or *light*, to look among all of them.

![The name and the icon of a category](docs/images/category-edit.png)

**You use the [Clean Panels](https://superhivemarket.com/products/clean-panels) add-on, by Amandeep?** It also exists as
[Clean Panels Pro](https://superhivemarket.com/products/clean-panels-pro), the edition AddonRing
was tested with (7.1.0), and has [its own documentation](https://rantools.github.io/clean-panels/). It can filter the tabs of the sidebar by group. You can have
the same groups on both sides, with the same names and icons. This is optional: without Clean
Panels, this section does not show and the categories work the same.

Everything is in the **Clean Panels** section, under *Selected item*. It is closed at first: click
its title to open it.

#### From Clean Panels to AddonRing

If you already made your groups in Clean Panels:

1. Click **Import from Clean Panels...** (**1**).

![The import button](docs/images/clean-panels-button.png)

2. For each group, choose the category it goes to (**1**), a new one, or *Do not import*.
3. Check the plugins (**2**). Those that already have a category are not ticked: tick them only
   if you want to add this one.
4. Click **Import** (**3**).

![The preview of the import](docs/images/clean-panels.png)

Categories are only added, never removed, and Clean Panels is not modified. A category without an
icon takes the one of its group. If you change your groups later, import again. If a new version of Clean Panels stores its groups in another way,
AddonRing says so and changes nothing.

#### From AddonRing to Clean Panels

You sort your plugins once, in AddonRing, then you give the result to Clean Panels. AddonRing
never touches Clean Panels: it only makes a file, and you load it yourself.

1. **Make your backup first.** Open **Edit > Preferences > Add-ons**, find Clean Panels, open its
   settings and its **Config** tab, then click **Export Config** and choose where to save the file.
   It is your way back if you do not like the result.
2. In the AddonRing panel, click **Create Clean Panels file...** (**1**).

![The button that makes the file](docs/images/clean-panels-file-button.png)

3. A window reminds you to make your backup. Click **Choose where to save...**: a second window opens
   on your hub folder, with a name already filled in, `clean-panels-5.3-addonring.json` (`5.3` is your
   Blender). Go to another folder if you prefer, then click **Save for Clean Panels**.

![The steps](docs/images/clean-panels-file.png)

   If a plugin you sorted has no tab to show, the window says why: it is turned off in Blender, or
   not made for this version. It stays in its group and shows again once it works. AddonRing turns
   nothing on or off for you.

![Two plugins without a tab](docs/images/clean-panels-absent.png)

   The panel then shows where the file is. You can also choose
   another Clean Panels file that exists: AddonRing asks before it replaces it, since it may be your
   backup. **Cancel** changes nothing. It never writes over a file that is not from Clean Panels, nor
   over `CP-Config.json`, the settings Clean Panels is using.

![The question before replacing a file](docs/images/clean-panels-replace.png)

4. Back in the **Config** tab of Clean Panels, click **Import Config** and choose this file.

You do not like the result? Click **Import Config** again and choose your backup.

**Do not mix up the two files:**

| | Your backup | The AddonRing file |
|---|---|---|
| **Made by** | Clean Panels, with **Export Config** | AddonRing, with **Create Clean Panels file...** |
| **Where** | Where you choose, under the name you choose | Where you choose, `clean-panels-5.3-addonring.json` in your hub folder if you change nothing |
| **What is inside** | Your Clean Panels settings, as they were | The same settings, where the groups follow your AddonRing categories and icons |
| **What it is for** | Only to go back | The one to load in Clean Panels, with **Import Config** |

You have no file to give to AddonRing: it reads the present settings of Clean Panels by itself, and
never changes them. Make the file again each time your categories change. Import
Config replaces all the settings of Clean Panels by those of the file: if you change something in
Clean Panels, make the file again before importing it.

- A group with the same name, or the same meaning (*Fx* and *Effects*, *Rig* and *Rigging*, *Edit*
  and *Modeling*), takes the name used in AddonRing, and its icon if you chose one there.
- The groups that exist only in Clean Panels, and the plugins without a category in AddonRing,
  stay as they are.
- What is hidden in AddonRing is hidden here too. An **ignored** plugin is not in the import window and
  leaves its groups in the file. It keeps its categories: click **Stop ignoring** and it comes back.
  A plugin whose box is not ticked in **Repositories** is not added, but if it already is in a group of
  Clean Panels, it stays there.
- A plugin without a tab in the sidebar has nothing to filter: it is not added.
- Each Blender has its own Clean Panels settings: do it once in each.

### Make a major update of Blender

1. Choose the icon of its launcher in the list (**1**).
2. Click **Install 5.4.0 next to this version** (**2**).

![The icon list and the install button](docs/images/launcher-icon.png)

3. A window sums up what will be done. Click **Install** to start, or **Cancel**.

![Confirmation before the install](docs/images/install-dialog.png)

### Try a plugin that Blender refuses

**Try anyway** lets an old plugin go on working in a newer Blender, when its author set a maximum
version. Its line is then red. Click the line, then **Try anyway** (**1**), and test it on a copy of your
work. **Restore** then appears at the same place to undo it.

> **At your own risk.** The author did not plan the plugin for this Blender. Some work well, others only in
> part or not at all: it is case by case. If it does not work, click **Restore** and look for a newer
> version.

![The Try anyway button](docs/images/try-anyway.png)

### Start your new Blender

After a major update, your `Blender` folder contains:

- a new folder, `blender-5.4`: the new Blender, with your plugins and settings;
- a new file, `Blender 5.4.desktop`: its launcher. Double-click it to start the new
  Blender. If your system refuses, right-click it and choose **Allow Launching** (or
  the same option in *Properties*).

**To find it in your applications menu**, open a *terminal* (the window where you type
commands), copy this line, paste it with **Ctrl+Shift+V** and press **Enter**. Change
`5.4` to your version, and `~/Blender` if your folder is elsewhere (`~` means your home
folder):

```bash
ln -s ~/Blender/"Blender 5.4.desktop" ~/.local/share/applications/blender-5.4.desktop
```

If the icon does not show up at once, log out and in again.

**Your own icons**: create an `icons` folder in your `Blender` folder and put `.svg`
images in it. They appear in the list next to the install button.

## Settings

To open them: **Edit > Preferences...**, **Add-ons** on the left, search `AddonRing`,
then click the small arrow in front of its name. **You can leave everything as it is**,
except the API key if you use Superhive.

| Setting | What it is | Default |
|---|---|---|
| Hub folder | Your plugin library | `hub`, next to the Blender folder |
| Superhive API key | See step 3 | empty |
| Courses folder | Where courses and videos go, one folder per product | in your downloads folder |
| New Blender versions | Where a major update creates the `blender-X.Y` folder | next to the Blender folder |
| Launchers | Where its `.desktop` file is created | next to the Blender folder |
| Launcher icons | SVG icons offered in the list | `icons`, next to the Blender folder |
| Backups | Archives made before a minor update | `old`, next to the Blender folder |

![The folders of the Blender updates](docs/images/folders.png)

Changing a folder never moves the files already there. A folder that cannot be
used is shown in red, and the update refuses to start. An emptied field goes
back to its default.

## Problems

- **"Online access is disabled"**: tick **Allow Online Access** in Preferences >
  System.
- **Refresh refuses the key**: paste it again without a space before or after,
  or generate a new one.
- **"This Blender has no portable folder"**: see step 1.
- **"... was updated: restart Blender to finish"**, with an orange icon: this is not an error, the plugin
  is up to date. A part of the old one is still in memory: save your work, close Blender and open it
  again. The small icon on the right gives the reason.

  ![The advice to restart Blender](docs/images/restart.png)

- **"... is damaged: nothing was changed"**: the `.zip` in your hub is incomplete. Delete it, then download
  it again. The installed version still works.
- **"Old copy"** on a line: the plugin became a new kind of plugin, or its author changed its internal
  name, and the new one is installed beside it. Open the line and click **Uninstall** to remove the old one
  when you no longer need it.
- **The list is empty after an update of AddonRing**: press **Refresh**.
- **The new Blender does not work well**: after a minor update, extract the
  archive of the `old` folder; after a major update, your previous Blender is
  still there.

### A plugin does not work

To install, update and uninstall a plugin, AddonRing uses the official functions of Blender, the same as
those of its preferences. If an install goes wrong, or if a plugin has a problem:

1. Save your work, close Blender and open it again.
2. If the problem is still there, uninstall the plugin, restart Blender, then install it again. Its settings
   may be lost: write them down or export them first, if the plugin allows it.
3. If it goes on, please contact the author of the plugin: only they can correct it.

AddonRing is not responsible for the plugins, nor for an install that goes wrong.

Two things do not go through these functions of Blender: **Try anyway**, which changes the version limit in
the plugin's own file (**Restore** puts it back), and a **major update**, which copies your `portable`
folder, plugins included, into the new Blender.

## Contribute or take over

You would like AddonRing to work on Windows or macOS, to improve it, or to keep it alive over
time? You are welcome.

- **To talk about it**, write in the [**Discussions**](https://github.com/gwen-mkd/AddonRing/discussions) tab of the GitHub page.
- **To propose code**, send a *pull request*: it is read before being accepted or not.
- **To take over the project**, or a version for another system, say so in Discussions.

Please know this before you start: **the work you take on is yours**. The code, the tests on your
system and what comes after (fixes, new versions of Blender, questions of your users) are in your
hands; the author will not do them for you. Answers come when time allows, without any deadline.

You can also make your own **fork** without asking anyone, under the same license.

**If you share a fork, or code taken from AddonRing, you must name the author and the source**: keep the
[NOTICE](NOTICE) file and its copyright line. The license allows this condition (GPL-3.0, section 7(b)).
For example:

> Based on AddonRing, by gwen-mkd: https://github.com/gwen-mkd/AddonRing (GPL-3.0-or-later)

## Reference

**Blender line.** Running version, minor update (last number) and major update (middle or first
number). The public release list is read once when Blender starts, and again with the button
at the end of the line, on download.blender.org; it downloads nothing and respects Blender's "Allow Online
Access" setting.

- **Update to X.Y.Z**: asks first, downloads the release (official SHA-256 checked), tries it and
  saves the current version in `old/blender-<version>-backup-<time>.tar.gz` while Blender stays
  open. Once Blender is closed, a small separate script replaces the program files and opens
  Blender again. `portable/` is never touched; the old version is put back if the new one does
  not start. Linux portable installs only.
- **Install X.Y.Z next to this version**: asks first, then makes `blender-X.Y/` with a full copy of
  `portable/`, and a `Blender X.Y.desktop` launcher. The current install is not changed, an
  existing folder or launcher is never overwritten.

**Refresh.** Reads the hub folder, then the Superhive purchases when there is a key and online
access: one list, then one call per purchase, installed plugins first, three at a time, half a
second apart at least. When
the site answers "too many requests", every call waits and slows down. Ignored products are never
read; a course is read once. A product that cannot be read is named and the others are kept.
Everything read is remembered in `catalog.json`.

**Which version is proposed.** The highest one that fits this Blender and this system, from the
hub first, from Superhive when it is newer. In the hub, versions and Blender ranges are read from
the `blender_manifest.toml` (or `bl_info`) inside each archive. On Superhive only the file name
and the version title are known, so they are hints: once downloaded, the archive itself is read,
and the panel says so if it does not fit or is not newer. A beta is never proposed by itself, only listed. The three most recent files of
each plugin and system are listed; **Download files...** lists them all.

**An installed plugin and its files** are linked by the identifier inside the archive, else by the product
on Superhive, else by the same whole name: a name that only looks alike is another plugin.

**Files copied by hand** are linked to their Superhive product by their folder or by their exact
file name.

**Downloads.** Files go to `hub/<product>/`, courses and videos to `<Courses folder>/<product>/`. Three
files at a time, written as `.part`, size checked, then renamed. An existing file is never
overwritten: same content is kept, other content gets `-<file id>` in its name. A file name with
a folder part is refused. `hub.json` is backed up to `__CONFIG/backup-<time>/` before being
updated, and each download leaves a journal, `__CONFIG/sync-<time>.json`.

**Install and uninstall** use Blender's own functions and always ask first; hub files are never
deleted. Extensions go through "Install from Disk". Legacy add-ons (`bl_info`) are stopped and
unloaded first, and keep their settings. An archive is read in full before anything is replaced: a damaged
one changes nothing. When a plugin changes kind, the old one is disabled, never deleted, and its line says
"Old copy". "Restart
Blender to finish" shows when compiled code was loaded, when an old-style add-on was running, when
Blender left files for the next start, or when the plugin did not start again.

**Try anyway** is offered only for an installed plugin that Blender refuses because of the maximum
version set by its author. The `blender_version_max` line is removed from that plugin's own
`blender_manifest.toml`; the original is kept next to it (`.hub-original`) and put back by
**Restore**, or by itself if the plugin does not load. Blender is not modified. Updating the
plugin ends the trial.

**Your choices** (types, labels, categories and their icons, ignored) are in the hub's `__CONFIG/catalog.json`. If
that file cannot be read, it is never overwritten: the panel shows a warning and nothing is saved
until it is fixed or restored from `__CONFIG/backup-*`.

## License

Copyright (C) 2026 gwen-mkd. GPL-3.0-or-later, see [LICENSE](LICENSE), with the author attribution to
preserve, see [NOTICE](NOTICE). Provided without any warranty.
