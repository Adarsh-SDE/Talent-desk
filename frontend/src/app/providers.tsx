import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { DataRouter } from "react-router";
import { RouterProvider as DataRouterProvider } from "react-router/dom";
import { Toaster } from "sonner";
import { AuthProvider } from "@/features/auth/auth-provider";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: (failureCount, error) => {
        if (error instanceof Error && "status" in error) {
          const status = error.status;
          if (typeof status === "number" && status >= 400 && status < 500)
            return false;
        }
        return failureCount < 2;
      },
    },
  },
});

export function AppProviders({ router }: { router: DataRouter }) {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <DataRouterProvider router={router} />
        <Toaster position="top-right" richColors closeButton />
      </AuthProvider>
    </QueryClientProvider>
  );
}
