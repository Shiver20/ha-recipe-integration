/**
 * Return an error with its message in the user's language, if Home Assistant has a translation for it.
 *
 * Home Assistant itself always answers in English and sends along where the translation is.
 */
export const translateError = async (hass, error) => {
  const { translation_domain: domain, translation_key: key, translation_placeholders: values } = error;
  let message = error.message ?? String(error);
  if (domain && key) {
    try {
      const localize = await hass.loadBackendTranslation("exceptions", domain);
      message = localize(`component.${domain}.exceptions.${key}.message`, values ?? undefined) || message;
    } catch {
      // The English message is still better than none.
    }
  }
  return Object.assign(new Error(message), { translation_key: key });
};
