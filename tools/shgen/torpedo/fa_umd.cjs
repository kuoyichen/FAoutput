// 在 Node 載入 tools/ 下的瀏覽器 UMD 模組（repo 的 package.json 是 "type": "module"，不能直接 require）。
const fs = require("fs"), path = require("path");
const T = path.join(__dirname, "..", "..");
const cache = {};
function load(file) {
  const k = path.basename(file); if (cache[k]) return cache[k];
  const m = { exports: {} };
  new Function("module", "exports", "require", "self", fs.readFileSync(path.join(T, k), "utf8"))(m, m.exports, x => load(x), undefined);
  return (cache[k] = m.exports);
}
module.exports = load;
