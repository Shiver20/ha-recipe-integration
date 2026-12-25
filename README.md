<!-- ha-marketplace:exclude-start -->

# Recipe Collection

[![GitHub Release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)

![Project Maintenance][maintenance-shield]
[![Checks][checks-shield]][checks]

<!--
Uncomment and customize these badges if you want to use them:

[![BuyMeCoffee][buymecoffeebadge]][buymecoffee]
[![Discord][discord-shield]][discord]
-->

**✨ Develop in the cloud:** Want to contribute or customize this integration? Open it directly in GitHub Codespaces - no local setup required!

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/Shiver20/ha-recipe-integration?quickstart=1)

<!-- ha-marketplace:exclude-end -->

Recipe Collection adds a page for your own recipes to the Home Assistant sidebar. The recipes stay in your Home Assistant, without an account or a cloud service.

## ✨ Features

- **Recipes at a glance**: Every recipe is a tile with its cooking time
- **Import from a link**: Paste a link from Chefkoch or another recipe site, check the result, and save it with its photo
- **Photos**: Take a picture with your phone or choose one from the gallery
- **Search**: Find recipes by title or ingredient
- **Shopping list**: Choose the number of portions and put the ingredients you need on any to-do list
- **Made for the phone**: Read and enter whole recipes on a small screen
- **For the whole household**: Everyone who can sign in can add and edit recipes
- **Light and dark**: The page follows your Home Assistant theme, in English or German

<!-- ha-marketplace:exclude-start -->

## 🚀 Quick Start

### Step 1: Install the Integration

**Prerequisites:** Home Assistant 2026.12 or newer, which has the Marketplace built in (**Settings** → **Marketplace**).

In the Marketplace, open this repository and select **Download**. It loads right away, without a restart.

Click the button below to open this repository in the Marketplace:

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Shiver20&repository=ha-recipe-integration&category=integration)

An installation made through HACS earlier carries over to the Marketplace on its own.

> [!NOTE]
> The My Home Assistant redirect will first take you to a landing page. Click the button there to open your Home Assistant instance.

<details>
<summary><strong>Manual Installation (Advanced)</strong></summary>

If you prefer not to use the Marketplace:

1. Download `recipe_collection.zip` from the [latest release][releases]
2. Unpack it into a new folder `custom_components/recipe_collection/` in your Home Assistant configuration directory; its files are at the root of the archive
3. Restart Home Assistant

</details>

### Step 2: Set up the integration

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=recipe_collection)

Or go to **Settings** > **Devices & services**, select **Add integration**, and search for **Recipe Collection**. There is nothing to fill in.

<!-- ha-marketplace:exclude-end -->

## Using the page

Open **Recipes** in the sidebar and select **New** to enter a recipe. Only the title is required. To take a recipe from a website, enter its address under **Link to the source** and select **Load**. Select a tile to read a recipe, and the pencil to edit or delete it.

To use the shopping list, choose a to-do list once: go to **Settings** > **Devices & services** > **Recipe Collection** and select **Configure**.

More in the user guide: [getting started](docs/user/GETTING_STARTED.md), [configuration](docs/user/CONFIGURATION.md), and [examples](docs/user/EXAMPLES.md).

## Known limitations

- Importing works for sites that publish their recipes in the common format for search engines. Pages behind a login or a paywall cannot be read.
- Each recipe has one photo. Without one, the tile shows an icon that matches the title.
- The same ingredient from two recipes appears twice on the shopping list. Amounts are not added up.
- The integration provides no entities and no actions, so automations cannot use recipes.

## Troubleshooting

If the page is missing from the sidebar, reload the browser or restart the companion app. For anything else, see [troubleshooting](docs/user/GETTING_STARTED.md#troubleshooting).

<!-- ha-marketplace:exclude-start -->

## 🤝 Contributing

Contributions are welcome! Please open an issue or pull request if you have suggestions or improvements.

You have three options to set up a development environment — expand below for full details.

<details>
<summary><strong>Development Setup</strong></summary>

Options 1 and 2 provide the same fully-configured dev container with Home Assistant, Python 3.14, Node.js LTS, and all necessary tools; they differ only in where it runs. Option 3 sets up the checkout without a container.

### Option 1: GitHub Codespaces (Recommended) ☁️

Develop directly in your browser without installing anything locally!

1. Click the green **"Code"** button in this repository
2. Switch to the **"Codespaces"** tab
3. Click **"Create codespace on main"**
4. **Wait for setup** (2-3 minutes first time) — everything installs automatically
5. **Create a branch** before you change anything, because the codespace starts on `main`: `git switch -c fix/short-description`

> [!TIP]
> Codespaces gives you **60 hours/month free** for personal accounts. When you start Home Assistant (`script/develop`), port 8123 forwards automatically.

### Option 2: Local Development with VS Code 💻

#### Prerequisites

You'll need these installed locally:

- **A Docker-compatible container engine** — see options by platform:

  | Option                                                                                                                   | 🍎 macOS | 🐧 Linux | 🪟 Windows | Notes                                                                                                                                                                                                                                     |
  | ------------------------------------------------------------------------------------------------------------------------ | :------: | :------: | :--------: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
  | [Docker Desktop](https://www.docker.com/products/docker-desktop/)                                                        |    ✅    |    ✅    |     ✅     | **Easiest starting point for all platforms.** GUI-based, well-documented, one installer. Uses WSL2 as default backend on Windows (Hyper-V also available). Installation requires admin rights; daily use does not. Free for personal use. |
  | [OrbStack](https://orbstack.dev/) ⭐                                                                                     |    ✅    |    —     |     —      | **Recommended for macOS** once Docker Desktop feels slow. Starts in ~2s, much lighter on RAM/CPU, full Docker API compatibility. Free for personal use.                                                                                   |
  | [Docker CE](https://docs.docker.com/engine/install/) (native) ⭐                                                         |    —     |    ✅    |     —      | **Recommended for Linux.** Install directly via your package manager — no VM, no GUI, no overhead. Free.                                                                                                                                  |
  | [WSL2](https://learn.microsoft.com/windows/wsl/install) + [Docker CE](https://docs.docker.com/engine/install/ubuntu/) ⭐ |    —     |    —     |     ✅     | **Recommended for Windows** once you're comfortable with WSL2. Docker runs natively inside WSL2 — no GUI overhead. Requires one-time WSL2 setup. Free.                                                                                    |
  | [Rancher Desktop](https://rancherdesktop.io/)                                                                            |    ✅    |    ✅    |     ✅     | Open source by SUSE. GUI-based, uses WSL2 on Windows. Good alternative to Docker Desktop. Free.                                                                                                                                           |
  | [Colima](https://github.com/abiosoft/colima)                                                                             |    ✅    |    ✅    |     —      | CLI-only, very lightweight. Good for terminal-focused workflows. Free.                                                                                                                                                                    |

- **VS Code** with the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
- **Git** — macOS and Linux usually have it already; see below if not, or to get a newer version:
  - **🍎 macOS:** The system Git (`xcode-select --install`) works fine. Recommended: `brew install git` ([Homebrew](https://brew.sh/)) for a current version.
  - **🐧 Linux:** Usually pre-installed. If not: `sudo apt install git` (or your distro's equivalent).
  - **🪟 Windows + WSL2 ⭐:** Install Git _inside WSL2_ with `sudo apt install git`. Git on Windows itself is not needed — VS Code clones and operates entirely within WSL2.
  - **🪟 Windows + Docker Desktop:** Install via `winget install Git.Git` or download [Git for Windows](https://git-scm.com/download/win).
- **Hardware** — the devcontainer runs a full Home Assistant instance including Python tooling:

  |          | Minimum    | Recommended                           |
  | -------- | ---------- | ------------------------------------- |
  | **RAM**  | 8 GB       | 16 GB or more                         |
  | **CPU**  | 4 cores    | 8 cores or more                       |
  | **Disk** | 10 GB free | 20 GB free (SSD strongly recommended) |

> [!TIP]
> **Not sure which Docker option to pick?** Start with [Docker Desktop](https://www.docker.com/products/docker-desktop/) — it works on all platforms, has a GUI, and needs no extra setup. The ⭐ options are faster alternatives once you're comfortable. macOS and Linux offer the best devcontainer experience — containers run with no extra VM layer and file I/O is fast. Windows works well too; this integration uses named container volumes (files live inside WSL2, not on the Windows drive) to keep performance acceptable.

> [!NOTE]
> **New to Dev Containers?** See the [VS Code Dev Containers documentation](https://code.visualstudio.com/docs/devcontainers/containers#_system-requirements) for system requirements and how to install the extension. **Once the extension is installed, you're done** — this repository already ships a complete devcontainer configuration. You don't need to follow the rest of the VS Code guide; the setup steps below are all that's needed.

#### Setup Steps

1. **Clone in a Dev Container:**

   **🍎 macOS / 🐧 Linux:** Clone the repository and open the folder in VS Code → click **"Reopen in Container"** when prompted (or `F1` → **"Dev Containers: Reopen in Container"**).

   **🪟 Windows:** In VS Code, press `F1` → **"Dev Containers: Clone Repository in Named Container Volume..."** and enter the repository URL. This keeps files inside WSL2 for best I/O performance.

2. Wait for the container to build (2-3 minutes first time)

3. **Create a branch** for your change: `git switch -c fix/short-description`

4. **Start developing**:

   ```bash
   script/develop  # Home Assistant runs at http://localhost:8123
   ```

### Option 3: Without a Dev Container 🧑‍💻

Claude Code, Codex, OpenCode or GitHub Copilot can work on the repository directly — on your machine or in their
cloud environments. When a session starts, the agent's hook prepares the checkout: in a Claude Code cloud session it
installs everything by itself, and Codex cloud picks up the install command from `AGENTS.md`. Nothing has to be
configured in the cloud environment.

On your own machine, the scripts need bash 4.4 or newer (on macOS: `brew install bash`). Install
[mise](https://mise.jdx.dev/getting-started.html), which provides [uv](https://docs.astral.sh/uv/) and the other tools in
their pinned versions; without mise you have to install them yourself, and the setup stops when uv is missing. Then run:

```bash
script/setup/bootstrap  # Python, the tools from mise.toml, Home Assistant and the test dependencies
script/develop          # Home Assistant runs at http://localhost:8123
```

</details>
<!-- ha-marketplace:exclude-end -->

---

## 🤖 AI-Assisted Development

> [!NOTE]
> **Transparency Notice:** This integration was developed with assistance from AI coding agents (GitHub Copilot,
> Claude, and others). AI assistance by itself neither guarantees nor rules out software quality. To make an informed
> installation decision, review the project's stated maturity, known limitations, automated test coverage, real-device
> testing, and the extent of human review. The maintainer should replace the fields below with accurate project-specific
> details rather than implying checks that were not performed. See the blueprint's [`AI_POLICY.md`](AI_POLICY.md) for
> guidance.
>
> - **AI assistance:** limited / substantial / predominant
> - **Human review:** complete / partial / spot-checked / not performed
> - **Automated tests:** [describe or state "not performed"]
> - **Real-device or service testing:** [describe or state "not performed"]
> - **Work behind it:** [devices or accounts tested, how long it has been maintained, or state "not stated"]
> - **Maturity and known limitations:** [describe]
>
> If you encounter unexpected behavior, please [open an issue](../../issues) on GitHub.
>
> _This section can be removed or modified if AI assistance was not used in your integration's development._

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

<!-- ha-marketplace:exclude-start -->

---

**Made with ❤️ by [@Shiver20][user_profile]**

<!-- ha-marketplace:exclude-end -->

---

[checks]: https://github.com/Shiver20/ha-recipe-integration/actions/workflows/lint.yml
[checks-shield]: https://img.shields.io/github/actions/workflow/status/Shiver20/ha-recipe-integration/lint.yml?branch=main&label=checks&style=for-the-badge
[commits-shield]: https://img.shields.io/github/commit-activity/y/Shiver20/ha-recipe-integration.svg?style=for-the-badge
[commits]: https://github.com/Shiver20/ha-recipe-integration/commits/main
[license-shield]: https://img.shields.io/github/license/Shiver20/ha-recipe-integration.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-%40Shiver20-blue.svg?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/Shiver20/ha-recipe-integration.svg?style=for-the-badge
[releases]: https://github.com/Shiver20/ha-recipe-integration/releases
[user_profile]: https://github.com/Shiver20

<!-- Optional badge definitions - uncomment if needed:
[buymecoffee]: https://www.buymeacoffee.com/jpawlowski
[buymecoffeebadge]: https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?style=for-the-badge
[discord]: https://discord.gg/Qa5fW2R
[discord-shield]: https://img.shields.io/discord/330944238910963714.svg?style=for-the-badge
-->
