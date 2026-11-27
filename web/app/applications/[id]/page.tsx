import { Suspense } from "react";
import { Loading } from "@/components/common";
import { ProfileView } from "./profile-view";

export default function ApplicationPage({ params }: PageProps<"/applications/[id]">) {
  return (
    <Suspense fallback={<Loading what="Loading the profile" />}>
      {params.then(({ id }) => <ProfileView id={decodeURIComponent(id)} />)}
    </Suspense>
  );
}
