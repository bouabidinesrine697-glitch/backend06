from rest_framework import serializers
from .models import Trottinette, Maintenance, TrottinetteBooking
from accounts.models import User
from django.utils import timezone
from accounts.serializers import UserSerializer
from client.models import Client
from client.serializers import ClientSerializer

class TrottineteSerializer(serializers.ModelSerializer):
    class Meta:
        model= Trottinette
        fields="__all__"

class MaintenanceSerializer(serializers.ModelSerializer):
    class Meta:
        model= Maintenance
        fields="__all__"

class TrottinetteBookingSerializer(serializers.ModelSerializer):
    trottinette_details = TrottineteSerializer(source='Trottinette', read_only=True)
    client_details      = ClientSerializer(source='client', read_only=True)

    class Meta:
        model  = TrottinetteBooking
        fields = [
            'id',
            'Trottinette',
            'client',
            'trottinette_details',
            'client_details',
            'start_time',
            'end_time',
            'total_cost',
            'status'
        ]

    def validate_start_time(self, value):
        from datetime import timedelta
        # ✅ Allow up to 5 min in the past (clock drift between Android and server)
        if value < timezone.now() - timedelta(minutes=5):
            raise serializers.ValidationError("Le temps de démarrage ne peut pas être dans le passé")
        return value

    def validate_end_time(self, value):
        if value and value < timezone.now():
            raise serializers.ValidationError("Le temps de fin ne peut pas être dans le passé")
        return value

    def validate(self, data):
        if data.get('end_time') and data.get('start_time'):
            if data['end_time'] <= data['start_time']:
                raise serializers.ValidationError(
                    "Le temps de fin doit être après le temps de démarrage"
                )

        trottinette = data.get('Trottinette')
        if trottinette:
            if trottinette.status != 'disponible' and not self.instance:
                raise serializers.ValidationError({
                    'Trottinette': f'Trottinette non disponible. État actuel: {trottinette.status}'
                })
            if trottinette.battery <= 20:
                raise serializers.ValidationError({
                    'Trottinette': f'Batterie insuffisante: {trottinette.battery}%'
                })

        client = data.get('client')
        if client and not Client.objects.filter(id=client.id).exists():
            raise serializers.ValidationError({
                'client': 'Utilisateur non valide'
            })

        return data