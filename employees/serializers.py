from rest_framework import serializers

from accounts.models import User
from accounts.serializers import UserSerializer
from .models import Department, Skill, EmployeeProfile


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ("id", "name")


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ("id", "name")


class EmployeeProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        source="user",
        write_only=True,
    )

    skill_ids = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(),
        many=True,
        write_only=True,
        required=False,
        source="skills",
    )

    skills = SkillSerializer(many=True, read_only=True)

    class Meta:
        model = EmployeeProfile
        fields = (
            "id",
            "user",
            "user_id",
            "department",
            "skills",
            "skill_ids",
            "max_hours_per_week",
            "can_work_night_shift",
            "is_active",
        )