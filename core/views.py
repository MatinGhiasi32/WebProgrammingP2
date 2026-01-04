from rest_framework import generics, permissions, status, views
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Avg, Q, Min
from .models import User, Ad, AdApplication, Comment, Ticket
from .serializers import UserSerializer, AdSerializer,  AdApplicationSerializer, CommentSerializer, ContractorListSerializer, PromoteUserSerializer, TicketSerializer, TicketReplySerializer, LoginSerializer, SelectContractorSerializer
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from rest_framework import serializers
from django.shortcuts import get_object_or_404


# --- AUTHENTICATION VIEWS ---

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

class LoginView(views.APIView):
    permission_classes = [permissions.AllowAny]

    # This decorator tells Swagger: "Use this serializer to make the input box"
    @extend_schema(request=LoginSerializer)
    def post(self, request):
        login_id = request.data.get('login_id')
        password = request.data.get('password')

        if not login_id or not password:
            return Response({'error': 'Fields missing'}, status=400)

        user = User.objects.filter(
            Q(username=login_id) | Q(email=login_id) | Q(phone_number=login_id)
        ).first()

        if user and user.check_password(password):
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'role': user.role,
            }, status=200)
        
        return Response({'error': 'Invalid credentials'}, status=401)


class ApplyForAdView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk)

        # 1. Check if user is a Contractor
        if request.user.role != User.CONTRACTOR:
            return Response({"error": "Only contractors can apply."}, status=403)

        # 2. Check if Ad is Open
        if ad.status != Ad.STATUS_OPEN:
            return Response({"error": "This ad is not open for applications."}, status=400)

        # 3. Check if already applied
        if AdApplication.objects.filter(ad=ad, contractor=request.user).exists():
            return Response({"error": "You have already applied for this ad."}, status=400)

        # 4. Create Application
        application = AdApplication.objects.create(ad=ad, contractor=request.user)
        return Response(AdApplicationSerializer(application).data, status=201)
    


class SelectContractorView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=SelectContractorSerializer) 
    def post(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk)
        
        # 1. Permission: Only the Ad creator can select a contractor
        if ad.customer != request.user:
            return Response({"error": "You are not the owner of this ad."}, status=403)

        # 2. Validation: Ad must be OPEN
        if ad.status != Ad.STATUS_OPEN:
            return Response({"error": "This ad is not open."}, status=400)

        # 3. Get the contractor_id from the request body
        contractor_id = request.data.get('contractor_id')
        if not contractor_id:
            return Response({"error": "contractor_id is required."}, status=400)

        # 4. Verify the contractor actually applied
        application = get_object_or_404(AdApplication, ad=ad, contractor_id=contractor_id)

        # 5. EXECUTE SELECTION LOGIC
        ad.contractor = application.contractor
        ad.status = Ad.STATUS_ASSIGNED
        ad.save()

        return Response({
            "message": f"Contractor {application.contractor.username} assigned successfully.",
            "ad_status": ad.status
        }, status=200)
    

class AdListCreateView(generics.ListCreateAPIView):
    serializer_class = AdSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        # 1. Admin & Support: See EVERYTHING (including cancelled)
        if user.role in [User.ADMIN, User.SUPPORT]:
            return Ad.objects.all()

        # 2. Contractor: See OPEN ads + Ads assigned to THEM
        if user.role == User.CONTRACTOR:
            return Ad.objects.filter(
                Q(status=Ad.STATUS_OPEN) | Q(contractor=user)
            ).distinct()

        # 3. Customer: See THEIR OWN ads (even cancelled) + OPEN ads
        # (Assuming customers can browse open ads too)
        return Ad.objects.filter(
            Q(customer=user) | Q(status=Ad.STATUS_OPEN)
        ).distinct()

    def perform_create(self, serializer):
        if self.request.user.role != User.CUSTOMER:
             from rest_framework.exceptions import PermissionDenied
             raise PermissionDenied("Only customers can create ads.")
        serializer.save(customer=self.request.user)


class ContractorCompleteJobView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk)

        # Permission: Only the assigned contractor can do this
        if ad.contractor != request.user:
            return Response({"error": "You are not the assigned contractor."}, status=403)

        # State Check: Must be 'Assigned'
        if ad.status != Ad.STATUS_ASSIGNED:
            return Response({"error": "Job must be in 'Assigned' state to mark as done."}, status=400)

        # Action: Move to 'Waiting Confirmation'
        ad.status = Ad.STATUS_WAITING_CONFIRMATION
        ad.save()
        
        return Response({"message": "Job reported as done. Waiting for customer confirmation."}, status=200)


class CustomerVerifyJobView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk)

        # Permission: Only the owner can verify
        if ad.customer != request.user:
            return Response({"error": "You are not the owner of this ad."}, status=403)

        # State Check: Must be 'Waiting Confirmation'
        if ad.status != Ad.STATUS_WAITING_CONFIRMATION:
            return Response({"error": "Contractor has not reported this job as done yet."}, status=400)

        # Action: Finalize to 'Done'
        ad.status = Ad.STATUS_DONE
        ad.save()
        
        return Response({"message": "Job verified and completed."}, status=200)


# --- 4. NEW: Customer Cancels Ad ---
class CancelAdView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        ad = get_object_or_404(Ad, pk=pk)

        # Permission: Only owner (or Admin/Support)
        if ad.customer != request.user and request.user.role not in [User.ADMIN, User.SUPPORT]:
            return Response({"error": "Permission denied."}, status=403)

        # Logic: Cannot cancel if already 'Done'
        if ad.status == Ad.STATUS_DONE:
            return Response({"error": "Cannot cancel a completed job."}, status=400)

        # Action: Cancel
        ad.status = Ad.STATUS_CANCELLED
        ad.save()

        return Response({"message": "Ad cancelled successfully."}, status=200)
    


class CreateReviewView(generics.CreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        # We get the Ad ID from the URL
        ad_id = self.kwargs.get('pk') 
        ad = get_object_or_404(Ad, pk=ad_id)

        # 1. Permission: Only the Ad Owner can review
        if ad.customer != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only the ad owner can leave a review.")

        # 2. Logic: Ad must be DONE
        if ad.status != Ad.STATUS_DONE:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("You can only review completed jobs.")

        # 3. Logic: Prevent double reviews
        if Comment.objects.filter(ad=ad).exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError("You have already reviewed this job.")

        # Save: Automatically link the Ad, the Author, and the Contractor
        serializer.save(
            author=self.request.user,
            ad=ad,
            contractor=ad.contractor
        )


class UserProfileView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        # 1. Fetch the target user (the profile we are looking at)
        target_user = get_object_or_404(User, pk=pk)
        
        # 2. Basic Data (Common to everyone)
        response_data = {
            "id": target_user.id,
            "username": target_user.username,
            "role": target_user.role,
            "joined_at": target_user.date_joined,
        }

        # --- CASE A: TARGET IS A CONTRACTOR ---
        if target_user.role == User.CONTRACTOR:
             # 1. Count Completed Jobs
             total_jobs = Ad.objects.filter(contractor=target_user, status=Ad.STATUS_DONE).count()
             
             # 2. Calculate Average Rating
             avg_rating = Comment.objects.filter(contractor=target_user).aggregate(Avg('score'))['score__avg']
             if avg_rating is None:
                 avg_rating = 0

             # 3. Get Reviews
             reviews = Comment.objects.filter(contractor=target_user).order_by('-created_at')
             
             response_data.update({
                 "profile_type": "contractor",
                 "stats": {
                     "total_jobs_done": total_jobs,
                     "average_rating": round(avg_rating, 1)
                 },
                 "reviews": CommentSerializer(reviews, many=True).data
             })

        # --- CASE B: TARGET IS A CUSTOMER ---
        elif target_user.role == User.CUSTOMER:
            # 1. Get their Ads
            # Logic: We show OPEN ads (so contractors can find work) and DONE ads (history).
            # We HIDE 'Cancelled' ads as per your requirement.
            ads = Ad.objects.filter(customer=target_user).filter(
                Q(status=Ad.STATUS_OPEN) | Q(status=Ad.STATUS_DONE)
            ).order_by('-created_at')
            
            response_data.update({
                "profile_type": "customer",
                "posted_ads": AdSerializer(ads, many=True).data
            })

        return Response(response_data, status=200)
    

@extend_schema(
    parameters=[
        OpenApiParameter(
            name='min_score', 
            description='Filter by minimum individual score received (Worst Score)', 
            required=False, 
            type=OpenApiTypes.FLOAT
        ),
        OpenApiParameter(
            name='min_avg', 
            description='Filter by minimum average rating', 
            required=False, 
            type=OpenApiTypes.FLOAT
        ),
    ]
)
class ContractorListView(generics.ListAPIView):
    serializer_class = ContractorListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # 1. Base Query: All Contractors
        queryset = User.objects.filter(role=User.CONTRACTOR)

        # 2. Annotate Data (Calculate stats in DB)
        # - avg_rating: The average of all scores
        # - review_count: Total number of reviews
        # - worst_score: The LOWEST score they have ever received (for the "Minimum Rating" filter)
        queryset = queryset.annotate(
            avg_rating=Avg('received_comments__score'),
            review_count=Count('received_comments'),
            worst_score=Min('received_comments__score')
        )

        # 3. APPLY FILTERS
        
        # Case A: Filter by Minimum Average (e.g., ?min_avg=3)
        # "Contractors with an average score of below a value are not shown"
        min_avg = self.request.query_params.get('min_avg')
        if min_avg:
            try:
                queryset = queryset.filter(avg_rating__gte=float(min_avg))
            except ValueError:
                pass

        # Case B: Filter by Minimum Individual Score (e.g., ?min_score=3)
        # "Contractors with a minimum rating (worst score) of a number are not shown"
        # Meaning: If I filter by 4, and you have a 2-star review, you are hidden.
        min_score = self.request.query_params.get('min_score')
        if min_score:
            try:
                # We filter based on the 'worst_score' annotation
                queryset = queryset.filter(worst_score__gte=float(min_score))
            except ValueError:
                pass

        # 4. SORTING (Always by most comments)
        # "Either way the contractors are shown by most comments"
        return queryset.order_by('-review_count')
    

class PromoteUserView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    # Use extend_schema so Swagger shows the dropdown for roles
    @extend_schema(request=PromoteUserSerializer)
    def post(self, request, pk):
        # 1. Get the user we want to promote (Target)
        target_user = get_object_or_404(User, pk=pk)
        
        # 2. Get the new role from the request
        serializer = PromoteUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)
            
        new_role = serializer.validated_data['new_role']
        requester_role = request.user.role

        # 3. ENFORCE RULES
        
        # Rule A: Only Admins and Support can access this endpoint at all
        if requester_role not in [User.ADMIN, User.SUPPORT]:
            return Response({"error": "Permission denied."}, status=403)

        # Rule B: If trying to promote to ADMIN or SUPPORT...
        if new_role in [User.ADMIN, User.SUPPORT]:
            # ...Only an ADMIN can do this.
            if requester_role != User.ADMIN:
                return Response({"error": "Only Admins can promote users to Staff roles."}, status=403)

        # Rule C: If trying to promote to CONTRACTOR...
        if new_role == User.CONTRACTOR:
            # ...Admins OR Support can do this (Already checked in Rule A)
            pass 

        # 4. Apply Change
        target_user.role = new_role
        target_user.save()

        return Response({
            "message": f"User {target_user.username} promoted to {new_role}",
            "new_role": new_role
        }, status=200)
    

class TicketListCreateView(generics.ListCreateAPIView):
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        
        # Logic: Support/Admin sees ALL tickets. Normal users see THEIR tickets.
        if user.role in [User.SUPPORT, User.ADMIN]:
            return Ticket.objects.all().order_by('-created_at')
        else:
            return Ticket.objects.filter(author=user).order_by('-created_at')

    def perform_create(self, serializer):
        # Automatically set the logged-in user as the author
        serializer.save(author=self.request.user)


# --- NEW: Support Reply View ---
class TicketReplyView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=TicketReplySerializer)
    def post(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)
        
        # 1. Permission Check: Only Support or Admin can reply
        if request.user.role not in [User.SUPPORT, User.ADMIN]:
            return Response({"error": "Only support agents can reply to tickets."}, status=403)

        # 2. Validate Input
        serializer = TicketReplySerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        # 3. Update the Ticket
        response_text = serializer.validated_data['response']
        ticket.response = response_text
        ticket.status = 'closed' # Optional: Auto-close the ticket upon reply
        ticket.save()

        return Response({
            "message": "Reply sent successfully.",
            "ticket_id": ticket.id,
            "response": ticket.response
        }, status=200)