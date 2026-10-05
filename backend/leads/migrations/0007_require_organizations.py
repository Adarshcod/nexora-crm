from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("leads", "0006_customfield_organization_dataimport_organization_and_more"),
        ("core", "0002_seed_plans_and_attach_legacy_data"),
    ]
    operations = [
        migrations.AlterField(model_name="lead", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="leads", to="core.organization")),
        migrations.AlterField(model_name="dataimport", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="data_imports", to="core.organization")),
        migrations.AlterField(model_name="customfield", name="organization", field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="custom_fields", to="core.organization")),
    ]
