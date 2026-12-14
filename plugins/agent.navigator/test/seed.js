// Test-only module. Used exclusively in an empty preview profile.
window.__ModuleLoader__.load({
  id: "agent.navigator",
  meta: () => ({}),
  factory: () => ({
    inject: ["workspaces", "uiWorkspace", "sessions"],
    apply(ctx) {
      const paths = /*TEST_FOLDERS*/[];
      const pause = ms => new Promise(done => setTimeout(done, ms));
      async function seed() {
        const ws = ctx.get("workspaces");
        while (ws.list.getSnapshot().phase !== "ready") await pause(100);
        for (const [i, path] of paths.entries()) {
          const w = await ws.create({path});
          if (w.sessionIds.length) throw Error("Expected empty fixture");
          const sid = await ctx.get("uiWorkspace").connectWorkspace(w.workspaceId);
          const title = ["DeepSeek Harness", "Архитектор"][i];
          const result = await ctx.get("sessions").using(sid, {source:"workspaceOperation"},
            ref => ref.binding.session.rename(title));
          if (!result.ok) throw Error("Could not name test session");
        }
        await pause(1400);
        document.documentElement.dataset.navigatorTest = "ready";
      }
      seed();
    }
  })
});
