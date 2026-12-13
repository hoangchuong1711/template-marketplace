from django import forms
from catalog.models import Category


class ReportFilterForm(forms.Form):
    start = forms.DateField(required=False, label='Từ ngày', widget=forms.DateInput(attrs={'type': 'date'}))
    end = forms.DateField(required=False, label='Đến ngày', widget=forms.DateInput(attrs={'type': 'date'}))
    category = forms.ModelChoiceField(queryset=Category.objects.all(), required=False, label='Danh mục', empty_label='Tất cả danh mục')
    source = forms.ChoiceField(required=False, label='Kênh', choices=[('', 'Tất cả kênh'), ('direct', 'Trực tiếp'), ('facebook', 'Facebook'), ('google', 'Google'), ('newsletter', 'Bản tin')])
    data = forms.ChoiceField(required=False, label='Dữ liệu', choices=[('', 'Tất cả dữ liệu'), ('simulated', 'Mô phỏng'), ('real', 'Thực')])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from orders.models import Order, Download
        from .models import Event
        labels = dict(self.fields['source'].choices)
        sources = set()
        for model in [Order, Download, Event]:
            sources.update(model.objects.order_by().values_list('source', flat=True).distinct())
        sources.update(key for key in labels if key)
        self.fields['source'].choices = [('', 'Tất cả kênh')] + [(source, labels.get(source, source)) for source in sorted(sources) if source]

    def clean(self):
        data = super().clean()
        if data.get('start') and data.get('end') and data['start'] > data['end']:
            self.add_error('end', 'Ngày kết thúc phải sau ngày bắt đầu.')
        return data
