from django import template

register = template.Library()

@register.filter(name="get_item")
def get_item(d, key):
    """
    dict ішінен key бойынша мән алу.
    attempt.answers ішінде key int те, str та болуы мүмкін.
    """
    if d is None:
        return None
    try:
        return d.get(str(key)) or d.get(int(key))
    except Exception:
        return None
