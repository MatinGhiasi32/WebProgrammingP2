from rest_framework import serializers
from .models import User, Ad, Ticket, Comment

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone_number', 'role', 'password']

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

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
            'author', 'author_username', 'ad', 'created_at'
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
        read_only_fields = ['author']

    # Validation: Ensure the score is between 1 and 5 (as per assignment)
    def validate_score(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Score must be between 1 and 5.")
        return value