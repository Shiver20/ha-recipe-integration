# Configuration

You set up Recipe Collection once, and there is one collection for each Home Assistant.

## Options

Go to **Settings** > **Devices & services** > **Recipe Collection** and select **Configure**.

| Option            | Description                                                                                                  |
| ----------------- | ------------------------------------------------------------------------------------------------------------ |
| **Shopping list** | The to-do list that receives the ingredients you select in a recipe. Leave it empty to not use this feature. |

You can choose every to-do list that accepts new items, for example one from the **Shopping list** or **Local to-do** integration. If you rename the entity ID of the list, choose it again.

## Who can use the page

Everyone who can sign in to your Home Assistant can see, add, change, and delete recipes, not only administrators. Only administrators can change the options. To put ingredients on the shopping list, a user needs permission to control that to-do list.

## Language

The sidebar entry follows the language of Home Assistant under **Settings** > **System** > **General**. The page itself follows the language in each user's profile. German and English are available, and every other language shows English.

## Where your recipes are stored

Recipes are stored in the file `.storage/recipe_collection.recipes` in your configuration directory and are part of every Home Assistant backup. The photos are in the folder `recipe_collection/images` next to it. Each change is saved right away. Do not edit the file while Home Assistant is running.

## Photos

Home Assistant keeps two small versions of each photo, not the original. The place where the photo was taken and other details from the camera are removed. Only people who are signed in can open a photo.

If you replace or remove a photo, or delete its recipe, the files are deleted too.

## Data updates

The page loads the recipes when you open the list. If someone else changes a recipe while you have the list open, leave the list and open it again to see the change.
