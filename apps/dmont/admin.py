from django.contrib import admin

from .models import (
    Genre,
    Instrument,
    MediumOfPerformance,
    MediumOfPerformanceInstrument,
    Work,
)


class MediumOfPerformanceInstrumentInline(admin.TabularInline):
    model = MediumOfPerformanceInstrument
    extra = 1


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['genre_name', 'dmad_genre', 'parent']
    search_fields = ['genre_name', 'definition']


@admin.register(Instrument)
class InstrumentAdmin(admin.ModelAdmin):
    list_display = ['name', 'abbreviation', 'dmad_instrument', 'parent']
    search_fields = ['name', 'abbreviation', 'definition']


@admin.register(Work)
class WorkAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'dmad_work']
    search_fields = ['name', 'definition']


@admin.register(MediumOfPerformance)
class MediumOfPerformanceAdmin(admin.ModelAdmin):
    list_display = ['name', 'dmad_medium_of_performance_type', 'parent']
    search_fields = ['name']
    inlines = [MediumOfPerformanceInstrumentInline]


@admin.register(MediumOfPerformanceInstrument)
class MediumOfPerformanceInstrumentAdmin(admin.ModelAdmin):
    list_display = ['medium_of_performance', 'instrument', 'quantity', 'tuning', 'parent']
    search_fields = ['instrument__name', 'medium_of_performance__name', 'tuning']
