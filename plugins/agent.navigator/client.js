window.__ModuleLoader__.load({
  id: "agent.navigator",
  meta: () => ({}),
  factory(require) {
    const React = require("react");
    const {createPortal} = require("react-dom");
    const {createElement: h, useState, useLayoutEffect, useRef, useSyncExternalStore} = React;
    const bindings = /*LOCAL_BINDINGS*/[];
    const key = "agent.navigator.v1";
    const paths = {
      search: "M16.5 16.5 21 21 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0",
      down: "M6 9l6 6 6-6",
      right: "M9 6l6 6-6 6",
      folder: "M2 7V5a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7Zm0 2h20",
      chat: "M21 11.6a8.9 8.9 0 0 1-9 8.7 10 10 0 0 1-4-.9L3 21l1.6-4.9A8.8 8.8 0 0 1 3 11.6a9 9 0 0 1 18 0Z",
      layers: "m12 3 10 5-10 5L2 8l10-5ZM2 12l10 5 10-5M2 16l10 5 10-5",
      close: "m6 6 12 12M18 6 6 18",
      swap: "M4 8h16l-4-4M20 16H4l4 4"
    };
    function icon(name, size=16) {
      return h("svg", {width:size, height:size, viewBox:"0 0 24 24", fill:"none",
        stroke:"currentColor", strokeWidth:1.7, strokeLinecap:"round", strokeLinejoin:"round",
        "aria-hidden":true}, h("path", {d:paths[name]}));
    }
    const css = [
      '[class*="_regionArea"]:has(> .an-tree) > :not(.an-tree){display:none!important}',
      '.an-tree,.an-back{--an-ink:var(--dsw-alias-label-primary,CanvasText);--an-muted:var(--dsw-alias-label-secondary,GrayText);--an-soft:color-mix(in srgb,var(--an-ink) 6%,transparent);--an-line:color-mix(in srgb,var(--an-ink) 12%,transparent);color:var(--an-ink);font:inherit;min-width:0}',
      '.an-tree{padding:10px 4px 12px;display:flex;flex-direction:column;gap:2px}',
      '.an-tree svg,.an-back svg{flex:none}.an-tree svg{color:var(--an-muted)}',
      '.an-tree button,.an-back button{display:flex;align-items:center;gap:8px;text-align:left;color:inherit;width:100%;min-height:33px;background:transparent;cursor:pointer;border:0;border-radius:8px;padding:5px 8px;font:inherit;font-size:14px;line-height:20px}',
      '.an-tree button:hover,.an-back button:hover{background:var(--an-soft)}',
      '.an-tree button:focus-visible,.an-back button:focus-visible,.an-tree .an-search:focus-within{outline:2px solid #5087dd;outline-offset:-1px}',
      '.an-tree .an-search{display:flex;align-items:center;gap:7px;border:1px solid var(--an-line);border-radius:9px;padding:0 9px;margin:0 1px 13px;height:34px;background:var(--dsw-alias-fill-background,transparent)}',
      '.an-tree .an-search input{color:inherit;background:none;flex:1;min-width:0;padding:0;border:0;outline:none;font:inherit;font-size:13px}',
      '.an-tree .an-search input::placeholder{color:var(--an-muted)}',
      '.an-tree .an-clear{width:22px;min-height:22px;padding:3px}.an-tree .an-group{font-weight:600;font-size:13px}.an-group svg:first-child{color:#5482cc}',
      '.an-tree .an-project{padding-left:15px;font-weight:500}.an-tree .an-name{overflow:hidden;white-space:nowrap;text-overflow:ellipsis;flex:1}',
      '.an-tree .an-session{padding-left:39px;position:relative;font-size:13px}.an-session:before{position:absolute;content:"";left:22px;top:0;height:50%;width:8px;border:solid var(--an-line);border-width:0 0 1px 1px;border-radius:0 0 0 5px}',
      '.an-tree button[aria-current="page"]{color:var(--an-ink);background:color-mix(in srgb,#5789e8 16%,transparent);font-weight:500}.an-tree [aria-current="page"] svg{color:#5081d4}',
      '.an-tree .an-switch,.an-back button{color:var(--an-muted);font-size:12px}.an-tree .an-end{margin:13px 4px 0;border-top:1px solid var(--an-line);padding-top:6px}',
      '.an-tree .an-note{color:var(--an-muted);font-size:13px;padding:7px 12px;line-height:1.45}.an-tree button:disabled{opacity:.6;cursor:default}'
    ].join("\n");

    function readPreferences() {
      try { return JSON.parse(localStorage.getItem(key)) || {}; } catch { return {}; }
    }
    function regionOf(node) {
      for (let el=node.parentElement; el && el!==document.body; el=el.parentElement) {
        const regions=el.querySelectorAll('[class*="_regionArea"]');
        if (regions.length===1) return regions[0];
      }
      return null;
    }
    function useSnapshot(store) {
      return useSyncExternalStore(fn=>store.subscribe(fn),()=>store.getSnapshot());
    }
    const norm = path => String(path || "").replaceAll("\\","/").replace(/\/+$/,"").toLowerCase();
    function resolve(row, ws, sessions) {
      const matches=ws.items.filter(w=>w.sessionIds.includes(row.sessionId));
      if (matches.length!==1 || matches[0].workspaceId!==row.workspaceId ||
          !row.path || norm(matches[0].path)!==norm(row.path) ||
          ws.archivedSessionIds.includes(row.sessionId)) return null;
      const session=sessions.byId[row.sessionId];
      return session && norm(session.cwd)===norm(row.path) ? session : null;
    }
    function apply(ctx) {
      const workspaces=ctx.get("workspaces"), sessions=ctx.get("sessions"), ui=ctx.get("uiWorkspace");
      function Panel({wide}) {
        const marker=useRef(null);
        const [host,setHost]=useState(null);
        const [prefs,setPrefs]=useState(readPreferences);
        const [query,setQuery]=useState("");
        const [error,setError]=useState("");
        const ws=useSnapshot(workspaces.list), ss=useSnapshot(sessions.list);
        const selected=useSnapshot(ui.selection).sessionId;
        useLayoutEffect(()=>{setHost(wide && marker.current ? regionOf(marker.current) : null)},[wide]);
        function toggle(id, collapsed = !prefs[id]) {
          const next={...prefs,[id]:collapsed};
          setPrefs(next);
          try { localStorage.setItem(key,JSON.stringify(next)); } catch { setError("Не удалось сохранить вид панели"); }
        }
        const match=query.trim().toLowerCase();
        const visible=bindings.map(row=>{
          const session=resolve(row,ws,ss);
          return {row,session,title:session?.displayTitle || row.title};
        }).filter(({row,title})=>["Инфраструктура",row.label,title].some(t=>t.toLowerCase().includes(match)));
        function open(row) {
          if (!resolve(row,workspaces.list.getSnapshot(),sessions.list.getSnapshot())) {
            setError("Проверьте привязку сеанса"); return;
          }
          try { ui.openSession(row.sessionId); setError(""); }
          catch { setError("Сеанс недоступен. Откройте список Harness."); }
        }
        const name=text=>h("span",{className:"an-name"},text);
        function branch(id,kind,label,children) {
          const expanded=!!match || !prefs[id];
          return h("div",{key:id},
            h("button",{type:"button",className:kind==="layers"?"an-group":"an-project",
              "aria-expanded":expanded,onClick:()=>{if(match)setQuery("");toggle(id,expanded)}},
              icon(kind),name(label),icon(expanded?"down":"right",14)),
            expanded && children);
        }
        const switcher=h("button",{type:"button",className:"an-switch",onClick:()=>toggle("native")},
          icon("swap",15),prefs.native?"Навигатор проектов":"Все рабочие области");
        const tree=h("nav",{className:"an-tree","aria-label":"Навигатор проектов"},
          h("div",{className:"an-search"},icon("search"),
            h("input",{value:query,placeholder:"Найти проект или чат","aria-label":"Найти проект или чат",
              onChange:e=>setQuery(e.target.value),onKeyDown:e=>{if(e.key==="Escape"){e.stopPropagation();setQuery("")}
                if(e.key==="Enter" && visible.length===1 && visible[0].session)open(visible[0].row)}}),
            query && h("button",{type:"button",className:"an-clear","aria-label":"Очистить поиск",onClick:()=>setQuery("")},icon("close"))),
          visible.length ? branch("group","layers","Инфраструктура",visible.map(({row,session,title})=>
            branch(row.workspaceId,"folder",row.label,
              h("button",{type:"button",className:"an-session",disabled:!session,
                title:session ? title : "Проверьте папку и сеанс в Harness",
                "aria-current":session && selected===row.sessionId ? "page":undefined,onClick:()=>open(row)},
                icon("chat",15),name(session ? title : "Сеанс недоступен")))))
            : h("div",{className:"an-note",role:"status"},"Ничего не найдено"),
          error && h("div",{className:"an-note",role:"alert"},error),
          h("div",{className:"an-end"},switcher));
        return h(React.Fragment,null,h("span",{ref:marker,hidden:true}),
          host && wide && bindings.length>0 ? h(React.Fragment,null,h("style",null,css),
            prefs.native ? h("div",{className:"an-back"},switcher) : createPortal(tree,host)) : null);
      }
      ctx.slots.inject("sidebar.footer.action",()=>ctx.slots.register({
        name:"sidebar.footer.action",id:"agent-navigator"
      },Panel));
    }
    return {inject:["slots","sessions","workspaces","uiWorkspace"],apply};
  }
});
