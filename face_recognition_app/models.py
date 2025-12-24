from django.db import models
from django.core.validators import FileExtensionValidator
from employees.models import Employee


class FaceEncoding(models.Model):
    """Store face encodings and associated images"""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name='face_encodings')
    encoding_data = models.BinaryField()  # Pickled 128-D embedding
    image = models.ImageField(
        upload_to='face_images/%Y/%m/%d/',
        validators=[FileExtensionValidator(['jpg', 'jpeg', 'png'])]
    )
    quality_score = models.FloatField(default=0.0, help_text="Face quality assessment score")
    is_primary = models.BooleanField(default=False, help_text="Primary face image for this employee")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Face encoding for {self.employee.full_name}"
    
    class Meta:
        ordering = ['-is_primary', '-created_at']
        verbose_name = 'Face Encoding'
        verbose_name_plural = 'Face Encodings'

