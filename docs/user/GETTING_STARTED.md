# Getting started with Recipe Collection

Recipe Collection adds a page for your own recipes to the Home Assistant sidebar.

## Prerequisites

- Home Assistant 2026.12 or newer

You need no account, no device, and no internet connection.

## Installation

### From the Marketplace

1. Go to **Settings** > **Marketplace**.
2. Add `https://github.com/Shiver20/ha-recipe-integration` as a custom repository of the category **Integration**. The Marketplace asks you to connect a GitHub account for repositories outside its catalog.
3. Open **Recipe Collection** and select **Download**.

### Manually

1. Download `recipe_collection.zip` from the [latest release](https://github.com/Shiver20/ha-recipe-integration/releases).
2. Unpack it into a new folder `custom_components/recipe_collection/` in your Home Assistant configuration directory. Its files are at the root of the archive.
3. Restart Home Assistant.

## Set up the integration

1. Go to **Settings** > **Devices & services**.
2. Select **Add integration** and search for **Recipe Collection**.
3. Confirm the dialog.

The page appears in the sidebar as **Recipes**, or as **Rezepte** if Home Assistant is set to German.

## Add your first recipe

1. Open **Recipes** in the sidebar and select **New**.
2. Enter a title. Everything else, such as a photo, is optional.
3. Enter amount, unit, and name for each ingredient. The Enter key takes you to the next field, and after the name it adds another ingredient.
4. Write the preparation with one step per line.
5. Select **Save**.

[EXAMPLES.md](./EXAMPLES.md) shows which amounts the form understands.

## Removing the integration

1. Go to **Settings** > **Devices & services** > **Recipe Collection**.
2. Open the three-dot menu and select **Delete**.

Your recipes stay in the file `.storage/recipe_collection.recipes` and your photos in the folder `recipe_collection/images`, both in your configuration directory. If you add the integration again, they come back.

## Troubleshooting

### The page is missing from the sidebar

- Check under **Settings** > **Devices & services** that **Recipe Collection** is set up.
- Reload the browser. In the companion app, close the app and open it again.
- Check that you have not hidden the page in your own sidebar.

### A recipe is not saved

The form keeps what you entered and shows the reason. Check the connection to Home Assistant and select **Save** again.

### The page looks unchanged after an update

A page that was open during the update keeps its old version. Reload the browser, or close and reopen the companion app.

### A photo cannot be opened

The form accepts every format your browser can show. Photos in the HEIC format of an iPhone usually open only on Apple devices. On other devices, choose a JPEG, PNG, or WebP file.

### Ingredients do not arrive on the shopping list

- Check that a list is chosen in the options, see [CONFIGURATION.md](./CONFIGURATION.md#options).
- Check that the to-do list is available. The page shows the reason if Home Assistant refuses an item.

### Report a problem

Download the diagnostics from the three-dot menu of the integration and attach them to an [issue](https://github.com/Shiver20/ha-recipe-integration/issues). They contain versions and the number of your recipes, but not the recipes themselves.
