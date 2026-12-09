from django import forms
from .models import Category, ProductVersion


class CatalogFilterForm(forms.Form):
    q = forms.CharField(required=False, label='Tìm template')
    category = forms.ModelChoiceField(queryset=Category.objects.all(), required=False, label='Danh mục', empty_label='Tất cả danh mục')
    minimum = forms.IntegerField(required=False, min_value=0, label='Giá từ (VND)')
    maximum = forms.IntegerField(required=False, min_value=0, label='Giá đến (VND)')
    kind = forms.ChoiceField(required=False, label='Loại', choices=[('', 'Tất cả mức giá'), ('free', 'Miễn phí'), ('paid', 'Trả phí')])
    sort = forms.ChoiceField(required=False, label='Sắp xếp', choices=[('', 'Mới nhất'), ('price', 'Giá tăng dần'), ('-price', 'Giá giảm dần')])

    def clean(self):
        data = super().clean()
        if data.get('minimum') is not None and data.get('maximum') is not None:
            if data['minimum'] > data['maximum']:
                self.add_error('maximum', 'Giá đến phải lớn hơn hoặc bằng giá từ.')
        return data


class DraftForm(forms.ModelForm):
    category = forms.ModelChoiceField(queryset=Category.objects.all(), label='Danh mục')

    class Meta:
        model = ProductVersion
        fields = ['title', 'version_label', 'category', 'description', 'price_vnd', 'preview_url']
        widgets = {'description': forms.Textarea(attrs={'rows': 6})}
