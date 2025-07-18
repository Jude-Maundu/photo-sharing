from django.shortcuts import render

def index(request):
    """Serve the main React app"""
    return render(request, 'index.html')