from django.db import models
class Subject(models.Model):
    name=models.CharField(max_length=100); code=models.CharField(max_length=30)
    department=models.CharField(max_length=100); semester=models.PositiveSmallIntegerField()
    academic_year=models.CharField(max_length=20)
    cos=models.PositiveSmallIntegerField('Number of COs',default=5); pos=models.PositiveSmallIntegerField('Number of POs',default=5)
    qmap=models.JSONField(default=dict,editable=False); matrix=models.JSONField(default=dict,editable=False)
    class Meta: constraints=[models.UniqueConstraint(fields=['code','academic_year','semester'],name='uniq_subject')]
class Student(models.Model):
    subject=models.ForeignKey(Subject,on_delete=models.CASCADE,related_name='students')
    roll=models.CharField(max_length=50); name=models.CharField(max_length=100); marks=models.JSONField()
    class Meta:
        ordering=['roll']; constraints=[models.UniqueConstraint(fields=['subject','roll'],name='uniq_roll')]
