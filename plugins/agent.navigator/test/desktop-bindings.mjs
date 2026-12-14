// Local contract test. Does not send commands to the running application.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {homedir} from "node:os";
import {join} from "node:path";
import {runInNewContext} from "node:vm";

const home = join(homedir(), ".dsh");
const read = path => JSON.parse(readFileSync(path, "utf8"));
const data = read(join(home, "storages/workspace.json"));
const ws = {
  items: data.global.workspaceIds.map(workspaceId => ({
    workspaceId, ...data.tables.workspaces[workspaceId]
  })),
  archivedSessionIds: [...data.global.archivedSessionIds]
};
const byId = {};
const pilot = read(new URL("../../../workspace/private_artifacts/navigator/baseline-2026-12-14.json",
  import.meta.url)).projects.filter(p => p.pilot);
for (const project of pilot) {
  const sid = project.harness.sessionId;
  const rows = read(join(home, "storages/session_projcache/sessions", sid + ".json")).record.rows;
  byId[sid] = {id:sid, cwd:rows.workingDirectory.val, displayTitle:rows.title.val};
}
let mod, Panel;
const installed = readFileSync(join(home, "profiles/desktop/node_modules/agent.navigator/client.js"),"utf8");
const template = readFileSync(new URL("../client.js", import.meta.url),"utf8");
const [prefix,suffix] = template.split("/*LOCAL_BINDINGS*/[]");
assert.ok(installed.startsWith(prefix) && installed.endsWith(suffix));
JSON.parse(installed.slice(prefix.length, -suffix.length));
runInNewContext(installed, {window:{__ModuleLoader__:{load:m=>{mod=m;}}}});
const react = {
  createElement: (tag, props, ...children) => ({tag, props, children}),
  useRef: () => ({}),
  useLayoutEffect: () => {},
  useState: v => [v === null ? {} : typeof v === "function" ? v() : v, ()=>{}],
  useSyncExternalStore: (_,get) => get()
};
const plugin = mod.factory(name => name === "react" ? react : {createPortal:node=>node});
const calls = [];
const selection = {};
const store = value => ({getSnapshot:()=>value});
const services = {
  workspaces:{list:store(ws)}, sessions:{list:store({byId})},
  uiWorkspace:{selection:store(selection), openSession:id=>{calls.push(id); selection.sessionId=id;}}
};
plugin.apply({
  get: name=>services[name],
  slots:{inject:(_,register)=>register(), register:(_,component)=>{Panel=component;}}
});
function buttons(node) {
  if (Array.isArray(node)) return node.flatMap(buttons);
  if (node?.props?.className==="an-session") return [node];
  return node?.children?.flatMap(buttons) || [];
}
const render = () => buttons(Panel({wide:true}));
assert.equal(render().length,2);
for (const i of [0,1]) {
  const row = render()[i];
  assert.equal(row.props.disabled,false);
  assert.equal(row.props.title,pilot[i].harness.title);
  row.props.onClick();
  assert.equal(calls[i],pilot[i].harness.sessionId);
  assert.equal(render()[i].props["aria-current"],"page");
  const session = byId[calls[i]];
  const cwd = session.cwd;
  session.cwd = "other-folder";
  row.props.onClick();
  assert.equal(render()[i].props.disabled,true);
  session.cwd = cwd;
  ws.archivedSessionIds.push(calls[i]);
  row.props.onClick();
  assert.equal(render()[i].props.disabled,true);
  ws.archivedSessionIds.pop();
  assert.equal(calls.length,i+1);
  console.log("PASS",pilot[i].label, row.props.title, "ID, cwd mismatch, archive");
}
