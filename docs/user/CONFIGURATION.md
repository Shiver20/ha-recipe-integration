# Configuration

Recipe Collection has no options. You set it up once, and there is one collection for each Home Assistant.

## Who can use the page

Everyone who can sign in to your Home Assistant can see, add, change, and delete recipes, not only administrators.

## Language

The sidebar entry follows the language of Home Assistant under **Settings** > **System** > **General**. The page itself follows the language in each user's profile. German and English are available, and every other language shows English.

## Where your recipes are stored

Recipes are stored in the file `.storage/recipe_collection.recipes` in your configuration directory and are part of every Home Assistant backup. Each change is saved right away. Do not edit the file while Home Assistant is running.

## Data updates

The page loads the recipes when you open the list. If someone else changes a recipe while you have the list open, leave the list and open it again to see the change.
