import { Suspense } from "react";
import { Loading } from "@/components/common";
import { BoardView } from "./board-view";

export default function BoardPage({ params }: PageProps<"/jobs/[id]/board">) {
  return (
    <Suspense fallback={<Loading what="Loading the board" />}>
      {params.then(({ id }) => <BoardView id={decodeURIComponent(id)} />)}
    </Suspense>
  );
}
