import React, { useSyncExternalStore } from "react";
import ReactDOM from "react-dom/client";
import { RouterProvider } from "react-router-dom";

import { router } from "./app/routes";
import { ServerWakeScreen } from "./components/server-wake-screen";
import { serverStatus } from "./lib/server-status";
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/geist-mono/400.css";
import "@fontsource/geist-mono/600.css";
import "./styles.css";

function App() {
  // Quando a API volta depois da tela de espera, remonta as telas para buscarem os dados de novo.
  const generation = useSyncExternalStore(serverStatus.subscribe, () => serverStatus.get().generation);
  return (
    <>
      <RouterProvider key={generation} router={router} />
      <ServerWakeScreen />
    </>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
