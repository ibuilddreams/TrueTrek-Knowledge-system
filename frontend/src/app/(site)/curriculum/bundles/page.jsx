import { redirect } from "next/navigation";
import { ROUTES } from "@/constants/routes";

// `/curriculum/bundles` has no index of its own — the curriculum page's
// pathway section *is* the index, with a rail per bundle.
//
// It exists as a static segment rather than as nothing at all because without
// it this path would fall through to `/curriculum/[slug]`, the course detail
// page, and ask the API for a course slugged "bundles".
export default function CurriculumBundlesRoute() {
  redirect(`${ROUTES.CURRICULUM}#curriculum-pathway-cards`);
}
