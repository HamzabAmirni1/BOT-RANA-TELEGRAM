"""Localization strings for Arabic (ar), English (en), and French (fr)."""

from __future__ import annotations

SUPPORTED_LANGS = ("ar", "en", "fr")

TEXTS: dict[str, dict[str, str]] = {
    "ar": {
        "welcome": (
            "👋 <b>مرحباً بك {name} في بوت الأرقام الوهمية!</b>\n\n"
            "⚡ احصل على أرقام مؤقتة لتفعيل حساباتك (واتساب، تيليجرام، فيسبوك، جوجل، تيك توك...) بسرعة وأمان.\n\n"
            "💰 <b>رصيدك الحالي:</b> <code>{balance:.2f} {currency}</code>\n"
            "🌐 <b>المزود النشط:</b> <code>{provider}</code>\n\n"
            "اختر من الأزرار أسفله 👇"
        ),
        "btn_buy": "📱 شراء رقم",
        "btn_wallet": "💰 محفظتي وشحن الرصيد",
        "btn_orders": "📋 أرقامي وطلباتي",
        "btn_language": "🌐 اللغة / Language",
        "btn_support": "🆘 الدعم والمساعدة",
        "btn_admin": "⚙️ لوحة الإدارة",
        "btn_back_home": "🏠 القائمة الرئيسية",
        "btn_back": "🔙 رجوع",
        "btn_prev": "⬅️ السابق",
        "btn_next": "التالي ➡️",
        "choose_service": "📱 <b>اختر التطبيق أو الخدمة التي تريد تفعيلها:</b>",
        "choose_country": (
            "🌍 <b>الخدمة:</b> {service}\n"
            "اختر الدولة (السعر يشمل الضمان في حال عدم وصول الكود):"
        ),
        "no_countries": "❌ لا توجد أرقام متوفرة حالياً لهذه الخدمة. جرّب خدمة أخرى أو عد لاحقاً.",
        "confirm_buy": (
            "🧾 <b>تأكيد شراء الرقم</b>\n\n"
            "📱 <b>الخدمة:</b> {service}\n"
            "🌍 <b>الدولة:</b> {country}\n"
            "💵 <b>السعر:</b> <code>{price:.2f} {currency}</code>\n"
            "📦 <b>المتوفر:</b> {count}\n"
            "💰 <b>رصيدك:</b> <code>{balance:.2f} {currency}</code>\n\n"
            "هل تريد المتابعة والشراء؟"
        ),
        "btn_confirm_buy": "✅ تأكيد الشراء الآن",
        "insufficient_balance": (
            "❌ <b>رصيدك غير كافٍ!</b>\n\n"
            "💵 سعر الرقم: <code>{price:.2f} {currency}</code>\n"
            "💰 رصيدك الحالي: <code>{balance:.2f} {currency}</code>\n\n"
            "قم بشحن حسابك من قسم <b>محفظتي</b>."
        ),
        "purchase_failed": "❌ تعذّر حجز الرقم من المزود حالياً. لم يتم خصم أي مبلغ.\nالسبب: <code>{reason}</code>",
        "number_purchased": (
            "✅ <b>تم حجز الرقم بنجاح!</b>\n\n"
            "📱 <b>الخدمة:</b> {service}\n"
            "🌍 <b>الدولة:</b> {country}\n"
            "📞 <b>الرقم:</b> <code>{phone}</code> <i>(اضغط للنسخ)</i>\n"
            "💵 <b>التكلفة:</b> <code>{price:.2f} {currency}</code>\n"
            "🆔 <b>رقم الطلب:</b> <code>#{order_id}</code>\n\n"
            "⏳ <b>بانتظار وصول كود التفعيل (SMS)...</b>\n"
            "سيصلك الكود تلقائياً فور وصوله، أو اضغط على زر التحديث."
        ),
        "btn_check_sms": "🔄 تحديث / فحص الكود",
        "btn_cancel_order": "❌ إلغاء واسترجاع الرصيد",
        "sms_received": (
            "🎉 <b>وصل كود التفعيل بنجاح!</b>\n\n"
            "🆔 <b>الطلب:</b> <code>#{order_id}</code>\n"
            "📞 <b>الرقم:</b> <code>{phone}</code>\n"
            "🔑 <b>الكود:</b> <code>{code}</code>\n\n"
            "📩 الرسالة الكاملة:\n<code>{full_text}</code>"
        ),
        "sms_waiting": "⏳ لم يصل الكود بعد للرقم <code>{phone}</code>. انتظر قليلاً ثم أعد المحاولة.",
        "order_cancelled": (
            "♻️ <b>تم إلغاء الطلب واسترجاع المبلغ!</b>\n\n"
            "🆔 الطلب: <code>#{order_id}</code>\n"
            "📞 الرقم: <code>{phone}</code>\n"
            "💰 المبلغ المسترجع: <code>{price:.2f} {currency}</code>"
        ),
        "cannot_cancel": "⚠️ لا يمكن إلغاء هذا الطلب حالياً (قد يكون الكود وصل بالفعل أو الطلب منتهٍ).",
        "wallet_info": (
            "💰 <b>محفظتك الشخصية</b>\n\n"
            "🆔 <b>معرّف حسابك (ID):</b> <code>{user_id}</code>\n"
            "💵 <b>الرصيد المتاح:</b> <code>{balance:.2f} {currency}</code>\n"
            "📊 <b>إجمالي المشتريات:</b> <code>{total_spent:.2f} {currency}</code>\n"
            "🔢 <b>عدد الطلبات:</b> {orders_count}\n\n"
            "لشحن رصيدك، اضغط على زر <b>شحن الرصيد</b> بالأسفل 👇"
        ),
        "btn_deposit": "➕ شحن الرصيد",
        "deposit_instructions": (
            "💳 <b>طرق شحن الرصيد المتوفرة:</b>\n\n"
            "{payment_info}\n\n"
            "📌 معرّف حسابك للإرسال: <code>{user_id}</code>\n\n"
            "بعد الدفع، اضغط على <b>إرسال طلب شحن</b> وأدخل المبلغ وإثبات الدفع."
        ),
        "btn_submit_deposit": "📤 إرسال طلب شحن",
        "ask_deposit_amount": "💵 أرسل الآن <b>المبلغ</b> الذي قمت بتحويله (مثال: <code>10</code> أو <code>5.5</code>):",
        "invalid_amount": "❌ الرجاء إدخال رقم صحيح أكبر من 0.",
        "ask_deposit_proof": (
            "🧾 أرسل الآن <b>إثبات الدفع</b> (صورة الوصل أو رقم العملية/الملاحظة):\n"
            "أو أرسل /cancel للإلغاء."
        ),
        "deposit_submitted": (
            "✅ <b>تم إرسال طلب الشحن للإدارة بنجاح!</b>\n\n"
            "🆔 رقم الطلب: <code>#{deposit_id}</code>\n"
            "💵 المبلغ: <code>{amount:.2f} {currency}</code>\n\n"
            "سيتم مراجعته وإضافة الرصيد لحسابك في أقرب وقت."
        ),
        "deposit_approved_user": (
            "🎉 <b>تم قبول طلب الشحن الخاص بك!</b>\n\n"
            "🆔 رقم الطلب: <code>#{deposit_id}</code>\n"
            "➕ تمت إضافة: <code>{amount:.2f} {currency}</code>\n"
            "💰 رصيدك الجديد: <code>{balance:.2f} {currency}</code>"
        ),
        "deposit_rejected_user": (
            "❌ <b>تم رفض طلب الشحن</b> <code>#{deposit_id}</code>.\n"
            "تواصل مع الدعم لمزيد من التفاصيل."
        ),
        "orders_empty": "📭 لا توجد لديك أي طلبات أرقام حتى الآن.",
        "orders_list": "📋 <b>آخر طلباتك:</b>\n\nاختر أي طلب لعرض تفاصيله أو فحص الكود:",
        "order_detail": (
            "📄 <b>تفاصيل الطلب #{order_id}</b>\n\n"
            "📱 <b>الخدمة:</b> {service}\n"
            "🌍 <b>الدولة:</b> {country}\n"
            "📞 <b>الرقم:</b> <code>{phone}</code>\n"
            "💵 <b>السعر:</b> <code>{price:.2f} {currency}</code>\n"
            "📌 <b>الحالة:</b> {status}\n"
            "🔑 <b>الكود:</b> <code>{code}</code>"
        ),
        "choose_language": "🌐 <b>اختر لغتك المفضلة:</b>",
        "language_updated": "✅ تم تغيير اللغة بنجاح!",
        "support_text": (
            "🆘 <b>الدعم والمساعدة</b>\n\n"
            "📌 <b>طريقة الاستخدام:</b>\n"
            "1️⃣ اشحن رصيدك من قسم المحفظة.\n"
            "2️⃣ اختر التطبيق والدولة المناسبة.\n"
            "3️⃣ انسخ الرقم وأدخله في التطبيق.\n"
            "4️⃣ سيصلك كود التفعيل تلقائياً خلال ثوانٍ.\n"
            "5️⃣ إذا لم يصل الكود يمكنك الإلغاء واسترجاع رصيدك 100%.\n\n"
            "👤 <b>تواصل مع الدعم:</b> @{support}"
        ),
        "cancelled_action": "❌ تم إلغاء العملية.",
        "status_pending": "⏳ بانتظار الكود",
        "status_received": "✅ تم استلام الكود",
        "status_cancelled": "♻️ ملغى ومسترجع",
        "status_expired": "⌛ منتهي الصلاحية",
    },
    "en": {
        "welcome": (
            "👋 <b>Welcome {name} to the Virtual Numbers Bot!</b>\n\n"
            "⚡ Get temporary virtual phone numbers for OTP verification (WhatsApp, Telegram, Facebook, Google, TikTok...) fast and securely.\n\n"
            "💰 <b>Your Balance:</b> <code>{balance:.2f} {currency}</code>\n"
            "🌐 <b>Active Provider:</b> <code>{provider}</code>\n\n"
            "Choose an option below 👇"
        ),
        "btn_buy": "📱 Buy Number",
        "btn_wallet": "💰 My Wallet & Top-Up",
        "btn_orders": "📋 My Numbers",
        "btn_language": "🌐 Language",
        "btn_support": "🆘 Support & Guide",
        "btn_admin": "⚙️ Admin Panel",
        "btn_back_home": "🏠 Main Menu",
        "btn_back": "🔙 Back",
        "btn_prev": "⬅️ Prev",
        "btn_next": "Next ➡️",
        "choose_service": "📱 <b>Select the app or service to verify:</b>",
        "choose_country": (
            "🌍 <b>Service:</b> {service}\n"
            "Choose a country (automatic refund if no SMS arrives):"
        ),
        "no_countries": "❌ No numbers currently available for this service. Try another service or check back later.",
        "confirm_buy": (
            "🧾 <b>Confirm Purchase</b>\n\n"
            "📱 <b>Service:</b> {service}\n"
            "🌍 <b>Country:</b> {country}\n"
            "💵 <b>Price:</b> <code>{price:.2f} {currency}</code>\n"
            "📦 <b>Available:</b> {count}\n"
            "💰 <b>Your Balance:</b> <code>{balance:.2f} {currency}</code>\n\n"
            "Proceed with purchase?"
        ),
        "btn_confirm_buy": "✅ Confirm & Buy",
        "insufficient_balance": (
            "❌ <b>Insufficient Balance!</b>\n\n"
            "💵 Number Price: <code>{price:.2f} {currency}</code>\n"
            "💰 Your Balance: <code>{balance:.2f} {currency}</code>\n\n"
            "Please top up your balance in <b>My Wallet</b>."
        ),
        "purchase_failed": "❌ Failed to acquire number from provider. No funds were deducted.\nReason: <code>{reason}</code>",
        "number_purchased": (
            "✅ <b>Number Purchased Successfully!</b>\n\n"
            "📱 <b>Service:</b> {service}\n"
            "🌍 <b>Country:</b> {country}\n"
            "📞 <b>Number:</b> <code>{phone}</code> <i>(tap to copy)</i>\n"
            "💵 <b>Price:</b> <code>{price:.2f} {currency}</code>\n"
            "🆔 <b>Order ID:</b> <code>#{order_id}</code>\n\n"
            "⏳ <b>Waiting for SMS verification code...</b>\n"
            "The code will be sent automatically once received, or tap Refresh."
        ),
        "btn_check_sms": "🔄 Check SMS / Refresh",
        "btn_cancel_order": "❌ Cancel & Refund",
        "sms_received": (
            "🎉 <b>SMS Code Received!</b>\n\n"
            "🆔 <b>Order:</b> <code>#{order_id}</code>\n"
            "📞 <b>Number:</b> <code>{phone}</code>\n"
            "🔑 <b>Code:</b> <code>{code}</code>\n\n"
            "📩 Full message:\n<code>{full_text}</code>"
        ),
        "sms_waiting": "⏳ No SMS yet for <code>{phone}</code>. Please wait a moment and try again.",
        "order_cancelled": (
            "♻️ <b>Order Cancelled & Refunded!</b>\n\n"
            "🆔 Order: <code>#{order_id}</code>\n"
            "📞 Number: <code>{phone}</code>\n"
            "💰 Refunded: <code>{price:.2f} {currency}</code>"
        ),
        "cannot_cancel": "⚠️ This order cannot be cancelled right now (SMS already received or order finished).",
        "wallet_info": (
            "💰 <b>Your Wallet</b>\n\n"
            "🆔 <b>User ID:</b> <code>{user_id}</code>\n"
            "💵 <b>Available Balance:</b> <code>{balance:.2f} {currency}</code>\n"
            "📊 <b>Total Spent:</b> <code>{total_spent:.2f} {currency}</code>\n"
            "🔢 <b>Total Orders:</b> {orders_count}\n\n"
            "Tap <b>Top Up Balance</b> below to add funds 👇"
        ),
        "btn_deposit": "➕ Top Up Balance",
        "deposit_instructions": (
            "💳 <b>Available Deposit Methods:</b>\n\n"
            "{payment_info}\n\n"
            "📌 Your Account ID: <code>{user_id}</code>\n\n"
            "After sending payment, tap <b>Submit Deposit Request</b> with the amount and proof."
        ),
        "btn_submit_deposit": "📤 Submit Deposit Request",
        "ask_deposit_amount": "💵 Send the <b>amount</b> you transferred (e.g. <code>10</code> or <code>5.5</code>):",
        "invalid_amount": "❌ Please enter a valid number greater than 0.",
        "ask_deposit_proof": (
            "🧾 Now send your <b>payment proof</b> (receipt photo or transaction ID/note):\n"
            "Or send /cancel to abort."
        ),
        "deposit_submitted": (
            "✅ <b>Deposit request submitted!</b>\n\n"
            "🆔 Request ID: <code>#{deposit_id}</code>\n"
            "💵 Amount: <code>{amount:.2f} {currency}</code>\n\n"
            "An admin will review and credit your account shortly."
        ),
        "deposit_approved_user": (
            "🎉 <b>Your deposit request was approved!</b>\n\n"
            "🆔 Request ID: <code>#{deposit_id}</code>\n"
            "➕ Credited: <code>{amount:.2f} {currency}</code>\n"
            "💰 New Balance: <code>{balance:.2f} {currency}</code>"
        ),
        "deposit_rejected_user": (
            "❌ <b>Deposit request</b> <code>#{deposit_id}</code> <b>was rejected.</b>\n"
            "Please contact support for assistance."
        ),
        "orders_empty": "📭 You don't have any number orders yet.",
        "orders_list": "📋 <b>Your Recent Orders:</b>\n\nSelect an order to view details or check SMS:",
        "order_detail": (
            "📄 <b>Order #{order_id} Details</b>\n\n"
            "📱 <b>Service:</b> {service}\n"
            "🌍 <b>Country:</b> {country}\n"
            "📞 <b>Number:</b> <code>{phone}</code>\n"
            "💵 <b>Price:</b> <code>{price:.2f} {currency}</code>\n"
            "📌 <b>Status:</b> {status}\n"
            "🔑 <b>Code:</b> <code>{code}</code>"
        ),
        "choose_language": "🌐 <b>Select your preferred language:</b>",
        "language_updated": "✅ Language updated successfully!",
        "support_text": (
            "🆘 <b>Support & Guide</b>\n\n"
            "📌 <b>How it works:</b>\n"
            "1️⃣ Top up your balance from My Wallet.\n"
            "2️⃣ Pick the app and country.\n"
            "3️⃣ Copy the virtual number into the app.\n"
            "4️⃣ Receive your OTP code automatically within seconds.\n"
            "5️⃣ Cancel anytime before SMS arrival for a 100% refund.\n\n"
            "👤 <b>Support Contact:</b> @{support}"
        ),
        "cancelled_action": "❌ Action cancelled.",
        "status_pending": "⏳ Waiting SMS",
        "status_received": "✅ Code Received",
        "status_cancelled": "♻️ Cancelled & Refunded",
        "status_expired": "⌛ Expired",
    },
    "fr": {
        "welcome": (
            "👋 <b>Bienvenue {name} sur le Bot de Numéros Virtuels !</b>\n\n"
            "⚡ Obtenez des numéros temporaires pour recevoir vos codes SMS (WhatsApp, Telegram, Facebook, Google, TikTok...) rapidement.\n\n"
            "💰 <b>Votre Solde :</b> <code>{balance:.2f} {currency}</code>\n"
            "🌐 <b>Fournisseur Actif :</b> <code>{provider}</code>\n\n"
            "Choisissez une option ci-dessous 👇"
        ),
        "btn_buy": "📱 Acheter un numéro",
        "btn_wallet": "💰 Mon Portefeuille",
        "btn_orders": "📋 Mes Numéros",
        "btn_language": "🌐 Langue",
        "btn_support": "🆘 Support & Aide",
        "btn_admin": "⚙️ Panneau Admin",
        "btn_back_home": "🏠 Menu Principal",
        "btn_back": "🔙 Retour",
        "btn_prev": "⬅️ Précédent",
        "btn_next": "Suivant ➡️",
        "choose_service": "📱 <b>Choisissez l'application ou le service :</b>",
        "choose_country": (
            "🌍 <b>Service :</b> {service}\n"
            "Choisissez un pays (remboursement automatique si aucun SMS n'arrive) :"
        ),
        "no_countries": "❌ Aucun numéro disponible pour ce service actuellement.",
        "confirm_buy": (
            "🧾 <b>Confirmer l'achat</b>\n\n"
            "📱 <b>Service :</b> {service}\n"
            "🌍 <b>Pays :</b> {country}\n"
            "💵 <b>Prix :</b> <code>{price:.2f} {currency}</code>\n"
            "📦 <b>Disponible :</b> {count}\n"
            "💰 <b>Votre Solde :</b> <code>{balance:.2f} {currency}</code>\n\n"
            "Voulez-vous confirmer l'achat ?"
        ),
        "btn_confirm_buy": "✅ Confirmer l'achat",
        "insufficient_balance": (
            "❌ <b>Solde insuffisant !</b>\n\n"
            "💵 Prix : <code>{price:.2f} {currency}</code>\n"
            "💰 Solde actuel : <code>{balance:.2f} {currency}</code>\n\n"
            "Veuillez recharger votre compte dans <b>Mon Portefeuille</b>."
        ),
        "purchase_failed": "❌ Impossible d'obtenir le numéro. Aucun montant débité.\nRaison : <code>{reason}</code>",
        "number_purchased": (
            "✅ <b>Numéro acheté avec succès !</b>\n\n"
            "📱 <b>Service :</b> {service}\n"
            "🌍 <b>Pays :</b> {country}\n"
            "📞 <b>Numéro :</b> <code>{phone}</code> <i>(appuyez pour copier)</i>\n"
            "💵 <b>Prix :</b> <code>{price:.2f} {currency}</code>\n"
            "🆔 <b>Commande :</b> <code>#{order_id}</code>\n\n"
            "⏳ <b>En attente du code SMS...</b>\n"
            "Le code arrivera automatiquement ici, ou cliquez sur Actualiser."
        ),
        "btn_check_sms": "🔄 Vérifier / Actualiser",
        "btn_cancel_order": "❌ Annuler & Rembourser",
        "sms_received": (
            "🎉 <b>Code SMS reçu !</b>\n\n"
            "🆔 <b>Commande :</b> <code>#{order_id}</code>\n"
            "📞 <b>Numéro :</b> <code>{phone}</code>\n"
            "🔑 <b>Code :</b> <code>{code}</code>\n\n"
            "📩 Message complet :\n<code>{full_text}</code>"
        ),
        "sms_waiting": "⏳ Pas encore de SMS pour <code>{phone}</code>. Patientez un instant.",
        "order_cancelled": (
            "♻️ <b>Commande annulée et remboursée !</b>\n\n"
            "🆔 Commande : <code>#{order_id}</code>\n"
            "📞 Numéro : <code>{phone}</code>\n"
            "💰 Remboursé : <code>{price:.2f} {currency}</code>"
        ),
        "cannot_cancel": "⚠️ Cette commande ne peut plus être annulée.",
        "wallet_info": (
            "💰 <b>Mon Portefeuille</b>\n\n"
            "🆔 <b>ID Utilisateur :</b> <code>{user_id}</code>\n"
            "💵 <b>Solde disponible :</b> <code>{balance:.2f} {currency}</code>\n"
            "📊 <b>Total dépensé :</b> <code>{total_spent:.2f} {currency}</code>\n"
            "🔢 <b>Commandes :</b> {orders_count}\n\n"
            "Cliquez sur <b>Recharger</b> ci-dessous 👇"
        ),
        "btn_deposit": "➕ Recharger le solde",
        "deposit_instructions": (
            "💳 <b>Méthodes de paiement disponibles :</b>\n\n"
            "{payment_info}\n\n"
            "📌 Votre ID de compte : <code>{user_id}</code>\n\n"
            "Après le paiement, cliquez sur <b>Envoyer une demande</b>."
        ),
        "btn_submit_deposit": "📤 Envoyer une demande",
        "ask_deposit_amount": "💵 Envoyez le <b>montant</b> transféré (ex : <code>10</code> ou <code>5.5</code>) :",
        "invalid_amount": "❌ Veuillez entrer un montant valide supérieur à 0.",
        "ask_deposit_proof": (
            "🧾 Envoyez maintenant votre <b>preuve de paiement</b> (photo du reçu ou référence) :\n"
            "Ou envoyez /cancel pour annuler."
        ),
        "deposit_submitted": (
            "✅ <b>Demande de recharge envoyée !</b>\n\n"
            "🆔 Demande : <code>#{deposit_id}</code>\n"
            "💵 Montant : <code>{amount:.2f} {currency}</code>\n\n"
            "Un administrateur va valider votre paiement rapidement."
        ),
        "deposit_approved_user": (
            "🎉 <b>Votre recharge a été approuvée !</b>\n\n"
            "🆔 Demande : <code>#{deposit_id}</code>\n"
            "➕ Ajouté : <code>{amount:.2f} {currency}</code>\n"
            "💰 Nouveau solde : <code>{balance:.2f} {currency}</code>"
        ),
        "deposit_rejected_user": (
            "❌ <b>Demande de recharge</b> <code>#{deposit_id}</code> <b>refusée.</b>\n"
            "Contactez le support pour plus d'informations."
        ),
        "orders_empty": "📭 Vous n'avez encore aucune commande.",
        "orders_list": "📋 <b>Vos commandes récentes :</b>\n\nSélectionnez une commande pour voir les détails :",
        "order_detail": (
            "📄 <b>Détails commande #{order_id}</b>\n\n"
            "📱 <b>Service :</b> {service}\n"
            "🌍 <b>Pays :</b> {country}\n"
            "📞 <b>Numéro :</b> <code>{phone}</code>\n"
            "💵 <b>Prix :</b> <code>{price:.2f} {currency}</code>\n"
            "📌 <b>Statut :</b> {status}\n"
            "🔑 <b>Code :</b> <code>{code}</code>"
        ),
        "choose_language": "🌐 <b>Choisissez votre langue :</b>",
        "language_updated": "✅ Langue mise à jour avec succès !",
        "support_text": (
            "🆘 <b>Support & Guide</b>\n\n"
            "📌 <b>Comment ça marche :</b>\n"
            "1️⃣ Rechargez votre solde depuis Mon Portefeuille.\n"
            "2️⃣ Choisissez l'application et le pays.\n"
            "3️⃣ Copiez le numéro dans l'application.\n"
            "4️⃣ Recevez le code SMS automatiquement.\n"
            "5️⃣ Annulez avant réception pour un remboursement à 100%.\n\n"
            "👤 <b>Contact Support :</b> @{support}"
        ),
        "cancelled_action": "❌ Action annulée.",
        "status_pending": "⏳ En attente de SMS",
        "status_received": "✅ Code reçu",
        "status_cancelled": "♻️ Annulé & Remboursé",
        "status_expired": "⌛ Expiré",
    },
}


def t(lang: str, key: str, **kwargs: object) -> str:
    """Translate a key in the given language, falling back to English."""
    selected = TEXTS.get(lang, TEXTS["en"])
    template = selected.get(key) or TEXTS["en"].get(key, key)
    return template.format(**kwargs) if kwargs else template
