<!-- ha-marketplace:exclude-start -->

# Recipe Collection

[![GitHub Release][releases-shield]][releases]
[![Checks][checks-shield]][checks]
[![License][license-shield]](LICENSE)

<!-- ha-marketplace:exclude-end -->

Recipe Collection adds a page for your own recipes to the Home Assistant sidebar. Enter recipes by hand or load them from a link, and put the ingredients on your shopping list. The recipes stay in your Home Assistant, without an account or a cloud service.

<p align="center">
  <img src="docs/user/images/recipes.png" width="30%" alt="All recipes as tiles, with a search field above them">
  <img src="docs/user/images/recipe.png" width="30%" alt="A soup recipe converted to 6 portions, with a button that adds the ingredients to the shopping list">
  <img src="docs/user/images/import.png" width="30%" alt="The form for a new recipe in the dark theme, with a link to a website and the button Load">
</p>

## Features

- **Import from a link**: Paste a link from Chefkoch or another recipe site, check the result, and save it together with its photo.
- **Shopping list**: Choose the number of portions, clear what you have at home, and put the rest on a to-do list in Home Assistant.
- **Photos**: Take a picture with your phone or choose one from the gallery. Only people who are signed in can see it.
- **Categories**: Sort recipes into starters, main courses, desserts, drinks, and more, or add your own categories.
- **Search**: Find recipes by title, ingredient, or category.
- **For the whole household**: Everyone who can sign in can add, edit, and delete recipes.
- **For phone and computer**: The page adapts to the screen and follows your Home Assistant theme, in English or German.

<!-- ha-marketplace:exclude-start -->

## Installation

You need Home Assistant 2026.12 or newer.

1. Open this repository in the Marketplace and select **Download**. If it is not in the catalog, the Marketplace offers to add it as a custom repository first.

   [![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Shiver20&repository=ha-recipe-integration&category=integration)

2. Add the integration. There is nothing to fill in.

   [![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=recipe_collection)

Every step in detail, and the installation without the Marketplace: [getting started](docs/user/GETTING_STARTED.md#installation).

<!-- ha-marketplace:exclude-end -->

## Using the page

- **Add a recipe**: Open **Recipes** in the sidebar and select **New**. Only the title is required.
- **Import a recipe**: Select **New**, paste the address under **Link to the source**, and select **Load**. Nothing is saved until you select **Save**.
- **Fill the shopping list**: Choose a to-do list once under **Settings** > **Devices & services** > **Recipe Collection** > **Configure**. After that, every recipe with ingredients has a button for it.

The user guide has more: [getting started](docs/user/GETTING_STARTED.md), [configuration](docs/user/CONFIGURATION.md), and [examples](docs/user/EXAMPLES.md).

## Known limitations

- The import works for websites that publish their recipes in the common format for search engines. It cannot read pages behind a login or a paywall.
- Amounts that are not one clear number, such as `2-3 onions`, are not converted to other portions.
- The same ingredient from two recipes appears twice on the shopping list. Amounts are not added up.
- Each recipe has one photo. Without one, the page shows an icon that matches the title.
- The integration provides no entities and no actions, so automations cannot use recipes.

## Troubleshooting

If the page is missing from the sidebar, reload the browser or restart the companion app. For anything else, see [troubleshooting](docs/user/GETTING_STARTED.md#troubleshooting) or [open an issue](https://github.com/Shiver20/ha-recipe-integration/issues).

## Development status and use of AI

This is a young private project, and its first version is still being tested. AI coding agents wrote most of it, mainly Claude. So that you can decide whether to install it:

- **AI assistance**: Predominant, for code, tests, and documentation.
- **Human review**: Partial. The maintainer decides what is built, tries out every feature, and has read through the code, but is not a Python expert. No experienced developer has reviewed it.
- **Automated tests**: They cover storing recipes, photos, access rights, the import with saved sample pages, and the calculation of amounts. The look of the page is not tested automatically.
- **Tested by hand**: In a desktop browser with a development installation of Home Assistant, and with real recipes from Chefkoch.
- **Not tested yet**: Real phones, the companion app, and live pages of other recipe websites.

[`AI_POLICY.md`](AI_POLICY.md) describes how this project uses AI.

<!-- ha-marketplace:exclude-start -->

## Contributing

Bug reports, ideas, and pull requests are welcome. Start with [`CONTRIBUTING.md`](CONTRIBUTING.md). The repository contains a complete development environment that runs [in the browser with GitHub Codespaces](docs/development/CODESPACES.md), in a dev container in VS Code, or [directly on your computer](docs/development/LOCAL_SETUP.md). How the parts fit together is described in the [architecture](docs/development/ARCHITECTURE.md).

This integration is based on the [ha-integration-blueprint](https://github.com/jpawlowski/ha-integration-blueprint) by [@jpawlowski](https://github.com/jpawlowski).

<!-- ha-marketplace:exclude-end -->

## License

Recipe Collection is available under the [MIT License](LICENSE).

[checks]: https://github.com/Shiver20/ha-recipe-integration/actions/workflows/lint.yml
[checks-shield]: https://img.shields.io/github/actions/workflow/status/Shiver20/ha-recipe-integration/lint.yml?branch=main&label=checks&style=for-the-badge
[license-shield]: https://img.shields.io/github/license/Shiver20/ha-recipe-integration.svg?style=for-the-badge
[releases]: https://github.com/Shiver20/ha-recipe-integration/releases
[releases-shield]: https://img.shields.io/github/release/Shiver20/ha-recipe-integration.svg?style=for-the-badge
