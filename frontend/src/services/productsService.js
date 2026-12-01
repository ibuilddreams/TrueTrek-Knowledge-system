import { backendClient } from "./apiClient";

// The Store's merchandise. Not to be confused with `coursesService`, which
// backs the curriculum catalog — the two share nothing but a design system.

// --- Store (public, no auth required) --------------------------------------

export async function getPublicProducts({
  page = 1,
  pageSize = 12,
  search,
  category,
  sort,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (search) params.set("search", search);
  if (category) params.set("category", category);
  if (sort) params.set("sort", sort);
  return backendClient.get(`/products/public/?${params.toString()}`);
}

export async function getPublicProductFilters() {
  return backendClient.get("/products/public/filters/");
}

// Every category, including ones holding nothing yet — unlike the filters
// endpoint above, which only lists the ones with something published in them.
// This is what the admin form's dropdown offers.
export async function getProductCategories() {
  return backendClient.get("/products/public/categories/");
}

export async function getPublicProductBySlug(slug) {
  return backendClient.get(`/products/public/${encodeURIComponent(slug)}/`);
}

export async function getRelatedProducts(slug) {
  return backendClient.get(`/products/public/${encodeURIComponent(slug)}/related/`);
}

// --- Checkout ---------------------------------------------------------------

export async function placeProductOrder(payload) {
  return backendClient.post("/products/orders/", payload);
}

export async function getMyProductOrders({ page = 1, pageSize = 10 } = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  return backendClient.get(`/products/orders/my/?${params.toString()}`);
}

// --- Admin — catalog --------------------------------------------------------

export async function getAdminProducts({
  page = 1,
  pageSize = 10,
  search,
  status,
  category,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  if (category) params.set("category", category);
  return backendClient.get(`/products/?${params.toString()}`);
}

export async function getAdminProduct(id) {
  return backendClient.get(`/products/${id}/`);
}

// `payload` is a FormData — the form can carry photographs, so every write
// goes up as multipart rather than one shape for text and another for files.
export async function createProduct(payload) {
  return backendClient.post("/products/", payload);
}

export async function updateProduct(id, payload) {
  return backendClient.patch(`/products/${id}/`, payload);
}

export async function deleteProduct(id) {
  return backendClient.delete(`/products/${id}/`);
}

export async function getAdminProductStats() {
  return backendClient.get("/products/admin/stats/");
}

// --- Admin — categories -----------------------------------------------------

export async function createProductCategory(payload) {
  return backendClient.post("/products/categories/", payload);
}

export async function updateProductCategory(categoryId, payload) {
  return backendClient.patch(`/products/categories/${categoryId}/`, payload);
}

export async function deleteProductCategory(categoryId) {
  return backendClient.delete(`/products/categories/${categoryId}/`);
}

export async function reorderProductCategories(order) {
  return backendClient.patch("/products/categories/order/", { order });
}

// --- Admin — gallery --------------------------------------------------------

export async function uploadProductImages(productId, files) {
  const formData = new FormData();
  files.forEach((file) => formData.append("images", file));
  return backendClient.post(`/products/${productId}/images/`, formData);
}

// Upload and reorder share one URL — POST adds, PATCH rewrites the order.
export async function reorderProductImages(productId, order) {
  return backendClient.patch(`/products/${productId}/images/`, { order });
}

export async function deleteProductImage(imageId) {
  return backendClient.delete(`/products/images/${imageId}/`);
}

// --- Admin — variants -------------------------------------------------------

export async function getProductVariants(productId) {
  return backendClient.get(`/products/${productId}/variants/`);
}

export async function createProductVariant(productId, payload) {
  return backendClient.post(`/products/${productId}/variants/`, payload);
}

export async function updateProductVariant(variantId, payload) {
  return backendClient.patch(`/products/variants/${variantId}/`, payload);
}

export async function deleteProductVariant(variantId) {
  return backendClient.delete(`/products/variants/${variantId}/`);
}

// --- Admin — orders ---------------------------------------------------------

export async function getAdminProductOrders({
  page = 1,
  pageSize = 10,
  search,
  status,
} = {}) {
  const params = new URLSearchParams();
  params.set("page", page);
  params.set("page_size", pageSize);
  if (search) params.set("search", search);
  if (status) params.set("status", status);
  return backendClient.get(`/products/admin/orders/?${params.toString()}`);
}

export async function updateProductOrder(orderId, payload) {
  return backendClient.patch(`/products/admin/orders/${orderId}/`, payload);
}
