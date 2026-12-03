# نشر Tech Arabia على Cloudflare Pages

الموقع الحالي موقع ثابت (HTML وCSS وJavaScript وملف JSON)، لذلك يمكن نشره مباشرة على Cloudflare Pages من دون خادم أو قاعدة بيانات في المرحلة الأولى.

## قبل النشر
- تأكد أن المستودع `claudeproduction020-droid/tech-arabia` موجود على GitHub.
- فرع النشر الرئيسي هو `main`.
- لا توجد مفاتيح API أو أسرار مطلوبة للموقع في وضعه الحالي.
- لا تضف مفتاحاً سرياً إلى ملفات الموقع أو إلى GitHub.

## خطوات النشر من الهاتف
1. افتح https://dash.cloudflare.com/ وسجّل الدخول.
2. من القائمة اختر **Workers & Pages** ثم **Create** أو **Create application**.
3. اختر **Pages** ثم **Connect to Git** (قد تختلف تسمية الأزرار حسب واجهة Cloudflare).
4. اربط حساب GitHub واسمح بالوصول إلى مستودع `tech-arabia` فقط إن أمكن.
5. اختر المستودع `claudeproduction020-droid/tech-arabia` والفرع `main`.
6. إعدادات البناء لموقع HTML ثابت:
   - Framework preset: **None**
   - Build command: اتركه فارغاً
   - Build output directory: `/` أو جذر المشروع حسب الخيارات التي تعرضها لوحة Cloudflare
7. اضغط **Save and Deploy** وانتظر انتهاء النشر.
8. افتح رابط `pages.dev` الذي تمنحه Cloudflare، وجرب الصفحة الرئيسية ومقالاً والبحث وروابط سياسة الخصوصية ومعايير النشر.
9. بعد النشر، أرسل رابط `pages.dev` هنا لأجهز خريطة الموقع `sitemap.xml` بعنوان صحيح وأراجع إعدادات الفهرسة.

## التحديثات
أي تعديل يُحفظ في الفرع `main` على GitHub يمكن أن يطلق نشرًا جديدًا تلقائيًا بعد ربط المستودع بـ Cloudflare Pages.

## ملاحظة
هذا الملف دليل إرشادي فقط؛ لا يعني أن الموقع نُشر بالفعل أو أن حساب Cloudflare رُبط بالمستودع. لا نملك عنوان الموقع النهائي حتى الآن.
