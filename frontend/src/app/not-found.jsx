import { Link } from "react-router";
import { Button } from "@/components/ui/button";

/** Displays a recoverable page-not-found state. */
export function NotFound() {
  return (
    <section className="mx-auto max-w-lg py-20 text-center">
      <p className="text-sm font-semibold text-emerald-800">404</p>
      <h1 className="mt-2 text-3xl font-semibold">Page not found</h1>
      <p className="mt-3 text-sm text-stone-600">
        That page does not exist or may have moved.
      </p>
      <Button asChild className="mt-6">
        <Link to="/jobs">Return to jobs</Link>
      </Button>
    </section>
  );
}
