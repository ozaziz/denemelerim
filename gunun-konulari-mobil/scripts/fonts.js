// Amiri (Arapça) yazı tipini uygulamaya gömer; internet olmadan da düzgün görünür.
const fs = require("fs"), path = require("path");
const src = path.join(__dirname, "..", "node_modules", "@fontsource", "amiri", "files");
const dst = path.join(__dirname, "..", "www", "fonts");
fs.mkdirSync(dst, { recursive: true });
for (const w of ["400", "700"]) {
  fs.copyFileSync(path.join(src, `amiri-arabic-${w}-normal.woff2`), path.join(dst, `amiri-${w}.woff2`));
}
