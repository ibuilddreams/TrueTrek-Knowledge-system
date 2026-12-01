import StoreProductDetailPage from "@/components/features/store/detail/StoreProductDetailPage";

export const metadata = {
  title: "Product | Cool Nerdz",
  description: "Product photographs, options, pricing and delivery.",
};

export default async function StoreProductRoute({ params }) {
  const { slug } = await params;
  return <StoreProductDetailPage slug={slug} />;
}
