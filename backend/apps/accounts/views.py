from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import MarketingWorkspace
from .serializers import MarketingWorkspaceSerializer


class WorkspaceListCreateView(APIView):
    """
    GET: List workspaces (all for Platform Admin, company-scoped for Business Customer).
    POST: Create a workspace for the authenticated user's company.
    """

    def get(self, request):
        user = request.user
        if user.is_platform_admin():
            queryset = MarketingWorkspace.objects.select_related("company").all()
        else:
            queryset = MarketingWorkspace.objects.select_related("company").filter(
                company=user.company
            )

        serializer = MarketingWorkspaceSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        user = request.user
        if not user.company:
            return Response(
                {"error": "Your user account is not assigned to a company."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = MarketingWorkspaceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(company=user.company)
        return Response(serializer.data, status=status.HTTP_201_CREATED)