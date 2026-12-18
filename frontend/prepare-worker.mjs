// OpenNext 1.20.3 inlines *-manifest.json but Next 16.5 also reads
// server/preview-props.json. Bundle that private file with the server only.
// Fail on unexpected adapter changes instead of suppressing manifest errors.
import { readFile, writeFile } from "node:fs/promises";
import { prepareSocket } from "./worker-socket.mjs";

const file = ".open-next/server-functions/default/handler.mjs";
let source = await readFile(file, "utf8");
// The server also requires the middleware manifest dynamically at runtime.
const dynamic =
  'require((0,_path.join)(this.distDir,"server",_constants.FUNCTIONS_CONFIG_MANIFEST))';
if (source.includes(dynamic)) {
  const config = JSON.parse(
    await readFile(".next/server/functions-config-manifest.json", "utf8"),
  );
  source = source.replaceAll(dynamic, () => "(" + JSON.stringify(config) + ")");
}
const path = "/server/preview-props.json";
if (!source.includes('endsWith("' + path + '")')) {
  const props = JSON.parse(await readFile(".next" + path, "utf8"));
  const fallback =
    /throw new Error\(`Unexpected loadManifest\(\$\{(\w+)\}\) call!`\)/g;
  if ([...source.matchAll(fallback)].length !== 1)
    throw Error("Review the OpenNext manifest loader");
  source = source.replace(
    fallback,
    (statement, arg) =>
      "if(" +
      arg +
      '.endsWith("' +
      path +
      '"))return ' +
      JSON.stringify(props) +
      ";" +
      statement,
  );
}
// OpenNext installs both handlers, but its transform leaves two references
// to minified Next locals from the old dynamic loader. No custom handlers
// are configured by this project. Finish once the adapter has set its map.
const next = JSON.parse(
  await readFile(".next/required-server-files.json", "utf8"),
);
if (Object.keys(next.config.cacheHandlers ?? {}).length)
  throw Error("Review the Worker cache configuration");
source = source.replace(
  /(globalThis\[handlersSetSymbol\]=new Set\(globalThis\[handlersMapSymbol\]\.values\(\)\)),!\w+\)return;/g,
  "$1,true)return;",
);
const driver = JSON.parse(await readFile("node_modules/pg-cloudflare/package.json", "utf8"));
await writeFile(file, prepareSocket(source, driver.version));
