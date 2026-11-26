import { isRouteErrorResponse, Link, useRouteError } from "react-router";
import { AlertTriangle, ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
export function RouteErrorPage() {
  const error = useRouteError();
  const message = isRouteErrorResponse(error)
    ? error.statusText
    : "Something went wrong while loading this page.";
  return (
    <main className="grid min-h-svh place-items-center bg-[#f3f9ff] p-6 text-[#15344c]">
      <section className="max-w-md text-center">
        <div className="mx-auto mb-5 grid size-12 place-items-center rounded-2xl bg-sky-100 text-sky-800">
          <AlertTriangle />
        </div>
        <h1 className="text-2xl font-semibold">We hit a snag</h1>
        <p className="mt-2 text-sm text-stone-600">{message}</p>
        <Button asChild className="mt-6">
          <Link to="/jobs">
            <ArrowLeft size={16} /> Back to workspace
          </Link>
        </Button>
      </section>
    </main>
  );
}
