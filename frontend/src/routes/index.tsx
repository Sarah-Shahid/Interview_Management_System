import { createBrowserRouter } from "react-router";
import { AppLayout } from "@/components/AppLayout";
import { LoginPage } from "@/features/auth/LoginPage";
import { RequireAdmin, RequireAuth } from "@/features/auth/RequireAuth";
import { InterviewsPage } from "@/features/interviews/InterviewsPage";
import { NewInterviewPage } from "@/features/interviews/NewInterviewPage";
import { InterviewPage } from "@/features/interviews/InterviewPage";
import { CandidatesPage } from "@/features/candidates/CandidatesPage";
import { CandidateDetailPage } from "@/features/candidates/CandidateDetailPage";
import { QuestionsPage } from "@/features/questions/QuestionsPage";
import { UsersPage } from "@/features/admin/UsersPage";
import { SettingsPage } from "@/features/admin/SettingsPage";

export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <AppLayout />,
        children: [
          { path: "/", element: <InterviewsPage /> },
          { path: "/interviews/new", element: <NewInterviewPage /> },
          { path: "/interviews/:id", element: <InterviewPage /> },
          { path: "/candidates", element: <CandidatesPage /> },
          { path: "/candidates/:id", element: <CandidateDetailPage /> },
          { path: "/questions", element: <QuestionsPage /> },
          {
            element: <RequireAdmin />,
            children: [
              { path: "/admin/users", element: <UsersPage /> },
              { path: "/admin/settings", element: <SettingsPage /> },
            ],
          },
        ],
      },
    ],
  },
]);
