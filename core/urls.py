from django.urls import path
from . import views as v
urlpatterns=[path('',v.home,name='home'),path('s/<int:pk>/',v.subject,name='subject'),
 path('s/<int:pk>/questions/',v.qmap,name='qmap'),path('s/<int:pk>/matrix/',v.matrix,name='matrix'),
 path('s/<int:pk>/results/',v.results,name='results'),path('s/<int:pk>/export/<str:kind>/<str:part>/',v.export,name='export')]
