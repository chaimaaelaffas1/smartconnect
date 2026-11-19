// vérifie que React, TypeScript, Tailwind
// et la communication avec l'API FastAPI fonctionnent.
import { useEffect, useState } from "react";

// Forme de la réponse attendue de GET /health
interface HealthResponse {
  status: string;
  service: string;
}

// Les 3 états possibles de la connexion à l'API
type ApiState = "loading" | "connected" | "error";

const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL;

function App() {
  const [apiState, setApiState] = useState<ApiState>("loading");
  const [serviceName, setServiceName] = useState<string>("");

  // useEffect s'exécute après l'affichage du composant (ici : une seule fois, grâce à [])
  useEffect(() => {
    async function checkApi() {
      try {
        const response = await fetch(`${API_BASE_URL}/health`);
        if (!response.ok) {
          throw new Error(`Statut HTTP ${response.status}`);
        }
        const data: HealthResponse = await response.json();
        setServiceName(data.service);
        setApiState("connected");
      } catch {
        setApiState("error");
      }
    }
    checkApi();
  }, []);

  return (
    <main className="flex min-h-screen items-center justify-center bg-gray-50 p-4">
      <div className="w-full max-w-md rounded-2xl bg-white p-8 shadow-lg">
        <h1 className="text-3xl font-bold text-brand-600">SmartConnect</h1>
        <p className="mt-1 text-sm text-gray-500">
          Test de l'environnement
        </p>

        <ul className="mt-6 space-y-3 text-sm">
          <li className="flex items-center justify-between rounded-lg bg-gray-100 px-4 py-2">
            <span>React + TypeScript</span>
            <span className="font-semibold text-green-600">OK</span>
          </li>
          <li className="flex items-center justify-between rounded-lg bg-gray-100 px-4 py-2">
            <span>Tailwind CSS</span>
            <span className="font-semibold text-green-600">OK</span>
          </li>
          <li className="flex items-center justify-between rounded-lg bg-gray-100 px-4 py-2">
            <span>API FastAPI</span>
            {apiState === "loading" && (
              <span className="font-semibold text-gray-500">
                Vérification...
              </span>
            )}
            {apiState === "connected" && (
              <span className="font-semibold text-green-600">
                Connectée ({serviceName})
              </span>
            )}
            {apiState === "error" && (
              <span className="font-semibold text-red-600">Injoignable</span>
            )}
          </li>
        </ul>

        {apiState === "error" && (
          <p className="mt-4 rounded-lg bg-red-50 p-3 text-xs text-red-700">
            Vérifie que le back-end tourne sur {API_BASE_URL} et que
            CORS_ORIGINS contient http://localhost:5173.
          </p>
        )}
      </div>
    </main>
  );
}

export default App;
