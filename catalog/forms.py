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
    zip_file = forms.FileField(required=False, label='Gói ZIP (tối đa 5 MiB)')
    preview_image = forms.FileField(required=False, label='Ảnh JPEG/PNG/WebP')

    def clean(self):
        data = super().clean()
        if data.get('preview_image') and not data.get('zip_file'):
            from .models import VersionAsset
            if not self.instance.pk or not VersionAsset.objects.filter(version=self.instance).exists():
                self.add_error('zip_file', 'Cần upload ZIP cùng ảnh cho phiên bản mới.')
        return data

    def clean_zip_file(self):
        from .assets import validate_zip
        upload = self.cleaned_data.get('zip_file')
        if upload:
            from django.conf import settings
            if upload.size > settings.MAX_DEMO_ZIP_BYTES:
                raise forms.ValidationError('ZIP demo tối đa 5 MiB.')
            data = upload.read()
            return (data, validate_zip(data))
        return None

    def clean_preview_image(self):
        from .assets import clean_image
        upload = self.cleaned_data.get('preview_image')
        if upload:
            if upload.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Ảnh tối đa 5 MiB.')
            return clean_image(upload.read())
        return None

    class Meta:
        model = ProductVersion
        fields = ['title', 'version_label', 'category', 'description', 'price_vnd', 'preview_url']
        widgets = {'description': forms.Textarea(attrs={'rows': 6})}
