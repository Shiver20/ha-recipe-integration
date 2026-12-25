const MAX_EDGE = 2048;

/**
 * Turn whatever the user picked into an upright JPEG small enough to upload over a phone connection.
 *
 * The browser reads formats Home Assistant cannot, such as HEIC on an iPhone. Rejects when it cannot read the file.
 */
export const toJpeg = async (file) => {
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const factor = Math.min(1, MAX_EDGE / Math.max(image.naturalWidth, image.naturalHeight));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(image.naturalWidth * factor));
    canvas.height = Math.max(1, Math.round(image.naturalHeight * factor));
    const context = canvas.getContext("2d");
    context.fillStyle = "#fff";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.drawImage(image, 0, 0, canvas.width, canvas.height);
    return await new Promise((resolve, reject) => {
      canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("empty canvas"))), "image/jpeg", 0.88);
    });
  } finally {
    URL.revokeObjectURL(url);
  }
};

/** Turn the picture of an imported recipe into a file, as if the user had picked it. */
export const fromBase64 = (data) =>
  new Blob([Uint8Array.from(atob(data), (sign) => sign.charCodeAt(0))], { type: "image/jpeg" });

const KEEP_FOR = 12 * 60 * 60 * 1000;

/**
 * Return a function that gives recipes the photo addresses they had before.
 *
 * Every answer carries freshly signed addresses, valid for a day. Taking them each time would load all photos again.
 */
export const photoKeeper = () => {
  const kept = new Map();
  return (recipe) => {
    if (!recipe.bild) return recipe;
    const known = kept.get(recipe.bild);
    if (known && Date.now() - known.since < KEEP_FOR) return { ...recipe, bild_urls: known.urls };
    kept.set(recipe.bild, { urls: recipe.bild_urls, since: Date.now() });
    return recipe;
  };
};
