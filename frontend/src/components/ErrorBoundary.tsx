import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  error: Error | null;
}

export class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { error: null };

  // Appelée par React quand un enfant plante : on mémorise l'erreur pour afficher l'écran de secours
  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // En production on enverrait ceci à un service de suivi des erreurs ; ici : la console.
    console.error("Erreur d'affichage :", error, info.componentStack);
  }

  private handleReset = (): void => {
    this.setState({ error: null });
  };

  render(): ReactNode {
    if (this.state.error === null) {
      return this.props.children;
    }

    return (
      <div
        className="mx-auto max-w-lg rounded-xl border border-red-200 bg-white p-8 text-center shadow-sm"
        role="alert"
      >
        <p className="text-4xl">⚠️</p>
        <h1 className="mt-3 text-xl font-semibold text-gray-900">
          Une erreur est survenue
        </h1>
        <p className="mt-2 text-sm text-gray-600">
          Cette partie de l'application a rencontré un problème inattendu. Vos
          données ne sont pas perdues.
        </p>
        {/* Le détail technique n'est visible qu'en développement (jamais en production) */}
        {import.meta.env.DEV && (
          <pre className="mt-4 overflow-x-auto rounded-lg bg-gray-100 p-3 text-left text-xs text-red-700">
            {this.state.error.message}
          </pre>
        )}
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button
            type="button"
            onClick={this.handleReset}
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            Réessayer
          </button>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="rounded-lg bg-white px-4 py-2 text-sm font-medium text-gray-700 ring-1 ring-inset ring-gray-300 hover:bg-gray-50"
          >
            Recharger la page
          </button>
        </div>
      </div>
    );
  }
}
