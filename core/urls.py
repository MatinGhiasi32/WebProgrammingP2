from django.urls import path
from .views import (RegisterView, LoginView, AdListCreateView, ApplyForAdView, 
                    SelectContractorView, ContractorCompleteJobView, CustomerVerifyJobView, CancelAdView,
                    CreateReviewView, UserProfileView, PromoteUserView, TicketListCreateView, TicketReplyView, ContractorListView,
)
urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('ads/', AdListCreateView.as_view(), name='ad-list-create'),
    path('ads/<int:pk>/apply/', ApplyForAdView.as_view(), name='ad-apply'),
    path('ads/<int:pk>/select/', SelectContractorView.as_view(), name='ad-select'),
    path('ads/<int:pk>/complete/', ContractorCompleteJobView.as_view(), name='ad-complete'),
    path('ads/<int:pk>/verify/', CustomerVerifyJobView.as_view(), name='ad-verify'),
    path('ads/<int:pk>/cancel/', CancelAdView.as_view(), name='ad-cancel'),
    path('ads/<int:pk>/review/', CreateReviewView.as_view(), name='create-review'),
    path('users/<int:pk>/profile/', UserProfileView.as_view(), name='user-profile'),
    path('users/<int:pk>/promote/', PromoteUserView.as_view(), name='promote-user'),
    path('tickets/', TicketListCreateView.as_view(), name='ticket-list-create'),
    path('tickets/<int:pk>/reply/', TicketReplyView.as_view(), name='ticket-reply'),
    path('contractors/', ContractorListView.as_view(), name='contractor-list'),
]