import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
// Fonts are bundled, not loaded from Google: the app must work on bad venue Wi-Fi and make no outside requests.
import "@fontsource-variable/anek-devanagari/standard.css";
import "@fontsource/ibm-plex-sans/400.css";
import "@fontsource/ibm-plex-sans/500.css";
import "@fontsource/ibm-plex-sans/600.css";
import "@fontsource/ibm-plex-sans-devanagari/400.css";
import "@fontsource/ibm-plex-sans-devanagari/500.css";
import "@fontsource/ibm-plex-sans-devanagari/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/500.css";
import "./index.css";

// Six pages, all served by FastAPI; plain links between them, no router needed. Each loads only its own code.
const path = location.pathname;
const Page = lazy(() =>
  path.startsWith("/call") ? import("./Simulator")
    : path.startsWith("/dashboard") ? import("./Dashboard")
      : path.startsWith("/desk") ? import("./Desk")
      : path.startsWith("/attack-test") ? import("./AttackTest")
      : path.startsWith("/docs") ? import("./Docs")
        : import("./Home"));
createRoot(document.getElementById("root")!).render(<StrictMode><Suspense fallback={null}><Page /></Suspense></StrictMode>);
