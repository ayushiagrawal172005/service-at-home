import type { RouteObject } from "react-router";
import { AccountSecurityPage } from "../features/auth/AccountSecurityPage";
import { LogInPage } from "../features/auth/LogInPage";
import { RequireLogin } from "../features/auth/RequireLogin";
import { SignUpPage } from "../features/auth/SignUpPage";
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
          {
            element: <RequireLogin />,
            children: [
              { path: "account/security", element: <AccountSecurityPage /> },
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
