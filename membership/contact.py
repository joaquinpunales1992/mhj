"""The contact form, and what happens to a message once it is sent.

Replaces a mailto: to a mailbox that no longer exists. Messages are saved and read
in /admin/ (Contact messages). Deliberately no email is sent about them.
"""

import logging

from django import forms
from django.shortcuts import redirect, render
from django.urls import reverse

from membership.models import ContactMessage

logger = logging.getLogger(__name__)


class ContactForm(forms.ModelForm):
    # A honeypot: hidden from people, filled in by scripts that fill in
    # everything. Named to be worth filling in.
    website = forms.CharField(required=False)

    class Meta:
        model = ContactMessage
        fields = ("name", "email", "topic", "message", "from_url")
        labels = {
            "name": "Your name",
            "email": "Email",
            "topic": "What is it about?",
            "message": "Message",
        }
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "message": forms.Textarea(attrs={"rows": 7, "maxlength": 5000}),
            "from_url": forms.HiddenInput(),
        }


def _initial(request):
    """What we already know, so nobody has to type it."""
    topic = request.GET.get("topic", "")
    if topic not in dict(ContactMessage.TOPIC_CHOICES):
        topic = ContactMessage.TOPIC_GENERAL
    return {
        "email": request.user.email if request.user.is_authenticated else "",
        "topic": topic,
        # The page they came from. "This house" means nothing without it.
        "from_url": request.META.get("HTTP_REFERER", "")[:500],
    }


def contact(request):
    if request.method != "POST":
        return render(request, "contact.html", {
            "form": ContactForm(initial=_initial(request)),
            "sent": "sent" in request.GET,
        })

    form = ContactForm(request.POST)
    if not form.is_valid():
        return render(request, "contact.html", {"form": form}, status=400)

    # Redirected either way: a bot told it was caught tries again differently,
    # and a person who refreshes must not send the message twice.
    done = redirect(f"{reverse('contact')}?sent=1")
    if form.cleaned_data["website"]:
        logger.info("Contact form honeypot tripped; message dropped")
        return done

    message = form.save(commit=False)
    if request.user.is_authenticated:
        message.user = request.user
    message.save()
    return done
