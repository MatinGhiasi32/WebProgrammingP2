from rest_framework import serializers
from .models import User, Ad, Ticket, Comment, AdApplication

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        # REMOVED 'role' from fields so it cannot be set via API input
        fields = ['id', 'username', 'email', 'phone_number', 'password']

    def create(self, validated_data):
        # Force the role to always be CUSTOMER (Client) upon registration
        validated_data['role'] = User.CUSTOMER
        user = User.objects.create_user(**validated_data)
        return user

class AdApplicationSerializer(serializers.ModelSerializer):
    contractor_username = serializers.ReadOnlyField(source='contractor.username')
    contractor_avg_score = serializers.SerializerMethodField()

    class Meta:
        model = AdApplication
        fields = ['id', 'ad', 'contractor', 'contractor_username', 'contractor_avg_score', 'created_at']
        read_only_fields = ['contractor', 'ad']

    def get_contractor_avg_score(self, obj):
        # We will implement the actual math later, for now return placeholder
        return 0

class AdSerializer(serializers.ModelSerializer):
    customer_username = serializers.ReadOnlyField(source='customer.username')
    contractor_username = serializers.ReadOnlyField(source='contractor.username')

    class Meta:
        model = Ad
        fields = [
            'id', 'title', 'description', 'category', 'status', 
            'customer', 'customer_username', 'contractor', 'contractor_username',
            'execution_date', 'execution_location', 'created_at'
        ]
        read_only_fields = ['status', 'customer', 'contractor']

class TicketSerializer(serializers.ModelSerializer):
    author_username = serializers.ReadOnlyField(source='author.username')

    class Meta:
        model = Ticket
        fields = [
            'id', 'title', 'message', 'response', 'status', 
            'author', 'author_username', 'created_at'
        ]
        # Users shouldn't be able to change the status or write the response themselves
        read_only_fields = ['status', 'response', 'author']

class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.ReadOnlyField(source='author.username')

    class Meta:
        model = Comment
        fields = [
            'id', 'score', 'text', 'author', 'author_username', 
            'contractor', 'ad', 'created_at'
        ]
        read_only_fields = ['author', 'contractor', 'ad']

    # Validation: Ensure the score is between 1 and 5 (as per assignment)
    def validate_score(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Score must be between 1 and 5.")
        return value
    

class ContractorListSerializer(serializers.ModelSerializer):
    avg_rating = serializers.FloatField(read_only=True)
    review_count = serializers.IntegerField(read_only=True)
    # We don't necessarily need to show 'worst_score', but you can if you want debugging.

    class Meta:
        model = User
        fields = ['id', 'username', 'avg_rating', 'review_count']


class PromoteUserSerializer(serializers.Serializer):
    new_role = serializers.ChoiceField(choices=User.ROLE_CHOICES)


class TicketReplySerializer(serializers.Serializer):
    response = serializers.CharField(required=True)

class LoginSerializer(serializers.Serializer):
    login_id = serializers.CharField()
    password = serializers.CharField()

class SelectContractorSerializer(serializers.Serializer):
    contractor_id = serializers.IntegerField(required=True)