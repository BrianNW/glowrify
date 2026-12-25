import { createHash } from "node:crypto";
import { cp, mkdir, readFile, readdir, stat, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const repositoryDirectory = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const staticDirectory = path.join(repositoryDirectory, "public", "site");
const outputDirectory = process.argv[2] ? path.resolve(process.argv[2]) : undefined;

if (!outputDirectory) {
  throw new Error("Usage: node scripts/build-github-pages.mjs <empty-output-directory>");
}

const outputStats = await stat(outputDirectory).catch((error) => {
  if (error.code === "ENOENT") return undefined;
  throw error;
});
if (outputStats && (!outputStats.isDirectory() || (await readdir(outputDirectory)).length > 0)) {
  throw new Error("The GitHub Pages output directory must be empty.");
}

await mkdir(outputDirectory, { recursive: true });
for (const file of ["index.html", "pricing.html", "hours.html", "preparation.html", "post-op.html", "training.html", "training-intake.html", "styles.css", "pages-script.js", "favicon.ico"]) {
  await cp(path.join(staticDirectory, file), path.join(outputDirectory, file));
}
await cp(path.join(repositoryDirectory, "bookings.html"), path.join(outputDirectory, "bookings.html"));
await cp(path.join(staticDirectory, "images"), path.join(outputDirectory, "images"), { recursive: true });
await cp(
  path.join(repositoryDirectory, "images", "logo-transparent1.png"),
  path.join(outputDirectory, "images", "logo-transparent1.png"),
);
await cp(
  path.join(repositoryDirectory, "banner-video1.mp4"),
  path.join(outputDirectory, "banner-video1.mp4"),
);
await mkdir(path.join(outputDirectory, "documents"), { recursive: true });
await cp(
  path.join(repositoryDirectory, "public", "documents", "teeth-whitening-training-intake.pdf"),
  path.join(outputDirectory, "documents", "teeth-whitening-training-intake.pdf"),
);

const stylesHash = createHash("sha256")
  .update(await readFile(path.join(staticDirectory, "styles.css")))
  .digest("hex")
  .slice(0, 12);
const pathReplacements = [
  ["/site/index.html", "./index.html"],
  ["/site/pricing.html", "./pricing.html"],
  ["/site/hours.html", "./hours.html"],
  ["/site/preparation.html", "./preparation.html"],
  ["/site/post-op.html", "./post-op.html"],
  ["/training/intake", "./training-intake.html"],
  ["/training", "./training.html"],
  ["/documents/", "./documents/"],
];
const htmlFiles = ["index.html", "pricing.html", "hours.html", "preparation.html", "post-op.html", "training.html", "training-intake.html", "bookings.html"];

for (const file of htmlFiles) {
  const destination = path.join(outputDirectory, file);
  let html = await readFile(destination, "utf8");
  html = html.replace('href="styles.css"', `href="styles.css?v=${stylesHash}"`);
  html = html.replaceAll('src="script.js"', 'src="pages-script.js"');
  for (const [from, to] of pathReplacements) {
    html = html.replaceAll(`href="${from}`, `href="${to}`);
  }
  if (file !== "bookings.html") {
    html = html.replace(
      "</header>",
      `</header>\n    <aside class="pages-static-notice" role="note">Online booking and admin tools are not available on this static site. To ask about a visit, email <a href="mailto:glowrify.co@gmail.com">glowrify.co@gmail.com</a>.</aside>`,
    );
  }
  await writeFile(destination, html);
}

console.log(`Built GitHub Pages marketing site at ${outputDirectory}`);
