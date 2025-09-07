



import warnings



from django.conf import settings

from django.core.exceptions import ImproperlyConfigured



                                                       

                                                     

                                                      

                                                         

from django.core.mail.message import (

    DEFAULT_ATTACHMENT_MIME_TYPE,

    EmailAlternative,

    EmailAttachment,

    EmailMessage,

    EmailMultiAlternatives,

    forbid_multi_line_headers,

    make_msgid,

)

from django.core.mail.utils import DNS_NAME, CachedDnsName

from django.utils.deprecation import RemovedInDjango70Warning, deprecate_posargs

from django.utils.functional import Promise

from django.utils.module_loading import import_string



__all__ = [

    "CachedDnsName",

    "DNS_NAME",

    "EmailMessage",

    "EmailMultiAlternatives",

    "DEFAULT_ATTACHMENT_MIME_TYPE",

    "make_msgid",

    "get_connection",

    "send_mail",

    "send_mass_mail",

    "mail_admins",

    "mail_managers",

    "EmailAlternative",

    "EmailAttachment",

                                                                          

              

    "BadHeaderError",

    "SafeMIMEText",

    "SafeMIMEMultipart",

    "forbid_multi_line_headers",

]





@deprecate_posargs(RemovedInDjango70Warning, ["fail_silently"])

def get_connection(backend=None, *, fail_silently=False, **kwds):

    

    klass = import_string(backend or settings.EMAIL_BACKEND)

    return klass(fail_silently=fail_silently, **kwds)





@deprecate_posargs(

    RemovedInDjango70Warning,

    [

        "fail_silently",

        "auth_user",

        "auth_password",

        "connection",

        "html_message",

    ],

)

def send_mail(

    subject,

    message,

    from_email,

    recipient_list,

    *,

    fail_silently=False,

    auth_user=None,

    auth_password=None,

    connection=None,

    html_message=None,

):

    

    connection = connection or get_connection(

        username=auth_user,

        password=auth_password,

        fail_silently=fail_silently,

    )

    mail = EmailMultiAlternatives(

        subject, message, from_email, recipient_list, connection=connection

    )

    if html_message:

        mail.attach_alternative(html_message, "text/html")



    return mail.send()





@deprecate_posargs(

    RemovedInDjango70Warning,

    [

        "fail_silently",

        "auth_user",

        "auth_password",

        "connection",

    ],

)

def send_mass_mail(

    datatuple,

    *,

    fail_silently=False,

    auth_user=None,

    auth_password=None,

    connection=None,

):

    

    connection = connection or get_connection(

        username=auth_user,

        password=auth_password,

        fail_silently=fail_silently,

    )

    messages = [

        EmailMessage(subject, message, sender, recipient, connection=connection)

        for subject, message, sender, recipient in datatuple

    ]

    return connection.send_messages(messages)





def _send_server_message(

    *,

    setting_name,

    subject,

    message,

    html_message=None,

    fail_silently=False,

    connection=None,

):

    recipients = getattr(settings, setting_name)

    if not recipients:

        return



                               

    if all(isinstance(a, (list, tuple)) and len(a) == 2 for a in recipients):

        warnings.warn(

            f"Using (name, address) pairs in the {setting_name} setting is deprecated."

            " Replace with a list of email address strings.",

            RemovedInDjango70Warning,

            stacklevel=2,

        )

        recipients = [a[1] for a in recipients]



    if not isinstance(recipients, (list, tuple)) or not all(

        isinstance(address, (str, Promise)) for address in recipients

    ):

        raise ImproperlyConfigured(

            f"The {setting_name} setting must be a list of email address strings."

        )



    mail = EmailMultiAlternatives(

        subject="%s%s" % (settings.EMAIL_SUBJECT_PREFIX, subject),

        body=message,

        from_email=settings.SERVER_EMAIL,

        to=recipients,

        connection=connection,

    )

    if html_message:

        mail.attach_alternative(html_message, "text/html")

    mail.send(fail_silently=fail_silently)





@deprecate_posargs(

    RemovedInDjango70Warning, ["fail_silently", "connection", "html_message"]

)

def mail_admins(

    subject, message, *, fail_silently=False, connection=None, html_message=None

):

    

    _send_server_message(

        setting_name="ADMINS",

        subject=subject,

        message=message,

        html_message=html_message,

        fail_silently=fail_silently,

        connection=connection,

    )





@deprecate_posargs(

    RemovedInDjango70Warning, ["fail_silently", "connection", "html_message"]

)

def mail_managers(

    subject, message, *, fail_silently=False, connection=None, html_message=None

):

    

    _send_server_message(

        setting_name="MANAGERS",

        subject=subject,

        message=message,

        html_message=html_message,

        fail_silently=fail_silently,

        connection=connection,

    )





                           

_deprecate_on_import = {

    "BadHeaderError": "BadHeaderError is deprecated. Replace with ValueError.",

    "SafeMIMEText": (

        "SafeMIMEText is deprecated. The return value"

        " of EmailMessage.message() is an email.message.EmailMessage."

    ),

    "SafeMIMEMultipart": (

        "SafeMIMEMultipart is deprecated. The return value"

        " of EmailMessage.message() is an email.message.EmailMessage."

    ),

}





                           

def __getattr__(name):

    try:

        msg = _deprecate_on_import[name]

    except KeyError:

        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None

    else:

                                                       

        from django.core.mail import message



        warnings.warn(msg, category=RemovedInDjango70Warning)

        return getattr(message, name)

