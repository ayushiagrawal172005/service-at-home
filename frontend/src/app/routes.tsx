import { Navigate, type RouteObject } from "react-router";
import { SideNavLayout } from "../components/SideNavLayout";
import { AddressesPage } from "../features/account/AddressesPage";
import { ProfilePage } from "../features/account/ProfilePage";
import { AdminAuditLogPage } from "../features/admin/AdminAuditLogPage";
import { AdminBookingsPage } from "../features/admin/AdminBookingsPage";
import { AdminCategoriesPage } from "../features/admin/AdminCategoriesPage";
import { AdminDashboardPage } from "../features/admin/AdminDashboardPage";
import { AdminProvidersPage } from "../features/admin/AdminProvidersPage";
import { AdminUsersPage } from "../features/admin/AdminUsersPage";
import { RequireAdmin } from "../features/admin/RequireAdmin";
import { AccountSecurityPage } from "../features/auth/AccountSecurityPage";
import { LogInPage } from "../features/auth/LogInPage";
import { RequireLogin } from "../features/auth/RequireLogin";
import { SignUpPage } from "../features/auth/SignUpPage";
import { AvailabilityPage } from "../features/availability/AvailabilityPage";
import { BookingFormPage } from "../features/bookings/BookingFormPage";
import { BookingPage } from "../features/bookings/BookingPage";
import { MyBookingsPage } from "../features/bookings/MyBookingsPage";
import { ProviderBookingsPage } from "../features/bookings/ProviderBookingsPage";
import { CategoryPage } from "../features/catalog/CategoryPage";
import { HomePage } from "../features/home/HomePage";
import { ListingFormPage } from "../features/listings/ListingFormPage";
import { ListingPage } from "../features/listings/ListingPage";
import { MyListingsPage } from "../features/listings/MyListingsPage";
import { SearchPage } from "../features/listings/SearchPage";
import { ProviderProfilePage } from "../features/provider/ProviderProfilePage";
import { PublicProviderPage } from "../features/provider/PublicProviderPage";
import { ErrorPage } from "./ErrorPage";
import { AppLayout } from "./layout/AppLayout";
import { ACCOUNT_PAGES, ADMIN_PAGES, PROVIDER_PAGES } from "./navigation";

export const routes: RouteObject[] = [
  {
    element: <AppLayout />,
    children: [
      {
        // Errors render inside the layout, so the header and footer stay visible.
        errorElement: <ErrorPage />,
        children: [
          { index: true, element: <HomePage /> },
          { path: "signup", element: <SignUpPage /> },
          { path: "login", element: <LogInPage /> },
          { path: "categories/:slug", element: <CategoryPage /> },
          { path: "providers/:providerId", element: <PublicProviderPage /> },
          { path: "search", element: <SearchPage /> },
          { path: "services/:listingId", element: <ListingPage /> },
          {
            element: <RequireLogin />,
            children: [
              {
                path: "services/:listingId/book",
                element: <BookingFormPage />,
              },
              { path: "bookings", element: <MyBookingsPage /> },
              { path: "bookings/:bookingId", element: <BookingPage /> },
              {
                path: "account",
                element: (
                  <SideNavLayout
                    title="Your account"
                    label="Account"
                    pages={ACCOUNT_PAGES}
                  />
                ),
                children: [
                  { index: true, element: <Navigate to="profile" replace /> },
                  { path: "profile", element: <ProfilePage /> },
                  { path: "addresses", element: <AddressesPage /> },
                  { path: "security", element: <AccountSecurityPage /> },
                ],
              },
              {
                path: "provider",
                element: (
                  <SideNavLayout
                    title="Provider area"
                    label="Provider"
                    pages={PROVIDER_PAGES}
                  />
                ),
                children: [
                  { index: true, element: <Navigate to="profile" replace /> },
                  { path: "profile", element: <ProviderProfilePage /> },
                  { path: "bookings", element: <ProviderBookingsPage /> },
                  { path: "listings", element: <MyListingsPage /> },
                  { path: "availability", element: <AvailabilityPage /> },
                  { path: "listings/new", element: <ListingFormPage /> },
                  {
                    path: "listings/:listingId/edit",
                    element: <ListingFormPage />,
                  },
                ],
              },
              {
                path: "admin",
                element: <RequireAdmin />,
                children: [
                  {
                    element: (
                      <SideNavLayout
                        title="Admin console"
                        label="Admin"
                        pages={ADMIN_PAGES}
                      />
                    ),
                    children: [
                      {
                        index: true,
                        element: <Navigate to="dashboard" replace />,
                      },
                      { path: "dashboard", element: <AdminDashboardPage /> },
                      { path: "users", element: <AdminUsersPage /> },
                      { path: "bookings", element: <AdminBookingsPage /> },
                      { path: "providers", element: <AdminProvidersPage /> },
                      { path: "categories", element: <AdminCategoriesPage /> },
                      { path: "audit-log", element: <AdminAuditLogPage /> },
                    ],
                  },
                ],
              },
            ],
          },
          {
            path: "*",
            loader: () => {
              throw new Response("Not Found", { status: 404 });
            },
          },
        ],
      },
    ],
  },
];
