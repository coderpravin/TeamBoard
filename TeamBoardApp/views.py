from django.shortcuts import render
#from rest_framework.viewsets import ModelViewSet
from rest_framework import mixins, viewsets, status
from .serializers import RegisterSerializer, KBEntrySerializer
from django.contrib.auth.models import User
from django.contrib.auth import authenticate
#from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated
from .permissions import IsAdminUser
from django.db import transaction
from .models import KBEntry, QueryLog
from django.db.models import Q, Count

# Create your views here.

class RegisterViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer

    authentication_classes = []
    permission_classes = []

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid(raise_exception=True):
            user = serializer.save()

            #Generate Access Token
            access_token = AccessToken.for_user(user)


            return Response({
                "username" : user.username,
                "company_name" : user.company.company_name,
                "api_key" : user.company.api_key,
                "access" : str(access_token)
                
            }, status=status.HTTP_201_CREATED)

class LoginViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    authentication_classes = []
    permission_classes = []

    def create(self, request, *args, **kwargs):
        username = request.data.get('username')
        password = request.data.get('password')

        user = authenticate(
                username=username,
                password=password
                )

        if user is None:
            return Response({
                "error" : "Usernaem and password is invalid"
            }, status=status.HTTP_401_UNAUTHORIZED
            )
        access_token = AccessToken.for_user(user)

        return Response({
            'access':str(access_token),
            'company_name':user.company.company_name,
            'api_key':user.company.api_key
        })

class KBQueryViewSet(viewsets.ViewSet):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def create(self, request):
        search_term = request.data.get('search', '').strip()

        if not search_term:
            return Response({
                "error" : "search field required"
            }, status=status.HTTP_400_BAD_REQUEST)

        company = request.user.company

        with transaction.atomic():
            results = KBEntry.objects.filter(
                Q(question__icontains = search_term) |
                Q(answer__icontains = search_term)
            )   

            count = results.count()

            QueryLog.objects.create(
                company=company,
                search_term=search_term,
                results_count=count
            )

            serialized_results = KBEntrySerializer(
                results,
                many=True
            ).data

        return Response({
            "search": search_term,
            "count": count,
            "results": serialized_results
        }, status=status.HTTP_200_OK)


class UsageSummaryViewSet(viewsets.ViewSet):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAdminUser]

    def list(self, request):
        total_queries = QueryLog.objects.aggregate(
            total=Count('id')
        )['total']

        active_companies = QueryLog.objects.values(
            'company'
        ).distinct().count()

        top_search_terms = QueryLog.objects.values(
            'search_term'
        ).annotate(
            count = Count('id')
        ).order_by('-count')[:5]

        return Response({
            "total_queries" :total_queries,
            "active_companies" :active_companies,
            "top_search_terms" : list(top_search_terms)
        }, status=status.HTTP_200_OK)