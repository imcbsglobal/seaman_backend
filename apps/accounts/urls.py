from django.urls import path

from .views import (
    ClientLookupView,
    ClientUserDetailView,
    ClientUserListCreateView,
    ClientUserPasswordView,
    ClientUserTruncateView,
    CompanyView,
    LogoutView,
    MeView,
    RefreshTokenView,
    SuperAdminLoginView,
    UserLoginView,
    ChangePasswordView,
    ClearDeveloperDataView,
    UserPermissionsView,
    UserControlListView,
)

urlpatterns = [
    path("login/", UserLoginView.as_view()),
    path("refresh/", RefreshTokenView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("superadmin/login/", SuperAdminLoginView.as_view()),
    path("superadmin/client-lookup/", ClientLookupView.as_view()),
    path("superadmin/users/", ClientUserListCreateView.as_view()),
    path("superadmin/users/truncate_all/", ClientUserTruncateView.as_view()),
    path("superadmin/users/<int:pk>/", ClientUserDetailView.as_view()),
    path("superadmin/users/<int:pk>/password/", ClientUserPasswordView.as_view()),
    path("change-password/", ChangePasswordView.as_view()),
    path("company/", CompanyView.as_view()),
    path("me/", MeView.as_view()),
    path("developer/clear-data/", ClearDeveloperDataView.as_view()),
    path("user-control/users/", UserControlListView.as_view()),
    path("user-control/permissions/<str:username>/", UserPermissionsView.as_view()),
]