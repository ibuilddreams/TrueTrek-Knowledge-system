import CourseDetailPage from "@/components/features/courses/detail/CourseDetailPage";

export const metadata = {
  title: "Course Details | Cool Nerdz",
  description: "Course overview, what you'll learn, content, and instructors.",
};

export default async function CourseRoute({ params }) {
  const { slug } = await params;
  return <CourseDetailPage slug={slug} />;
}
