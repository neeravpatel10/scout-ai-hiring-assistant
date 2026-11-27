import { Suspense } from "react";
import { Loading } from "@/components/common";
import { RankingView } from "./ranking-view";

// Params are runtime data under Cache Components: read them inside Suspense (Next.js 16 dynamic-routes docs).
export default function JobPage({ params }: PageProps<"/jobs/[id]">) {
  return (
    <Suspense fallback={<Loading what="Loading the ranking" />}>
      {params.then(({ id }) => <RankingView id={decodeURIComponent(id)} />)}
    </Suspense>
  );
}
