import { Navigate, type RouteObject } from "react-router";
import { AccountLayout } from "../features/account/AccountLayout";
import { AddressesPage } from "../features/account/AddressesPage";
import { ProfilePage } from "../features/account/ProfilePage";
import { AdminCategoriesPage } from "../features/admin/AdminCategoriesPage";
import { RequireAdmin } from "../features/admin/RequireAdmin";
import { AccountSecurityPage } from "../features/auth/AccountSecurityPage";
import { LogInPage } from "../features/auth/LogInPage";
import { RequireLogin } from "../features/auth/RequireLogin";
import { SignUpPage } from "../features/auth/SignUpPage";
import { CategoryPage } from "../features/catalog/CategoryPage";
import { HomePage } from "../features/home/HomePage";
import { ErrorPage } from "./ErrorPage";
import { AppLayout } from "./layout/AppLayout";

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
          {
            element: <RequireLogin />,
            children: [
              {
                path: "admin",
                element: <RequireAdmin />,
                children: [
                  {
                    index: true,
                    element: <Navigate to="categories" replace />,
                  },
                  { path: "categories", element: <AdminCategoriesPage /> },
                ],
              },
              {
                path: "account",
                element: <AccountLayout />,
                children: [
                  { index: true, element: <Navigate to="profile" replace /> },
                  { path: "profile", element: <ProfilePage /> },
                  { path: "addresses", element: <AddressesPage /> },
                  { path: "security", element: <AccountSecurityPage /> },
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
