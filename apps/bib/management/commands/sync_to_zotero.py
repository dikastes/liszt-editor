import requests
import sys
from django.core.management.base import NoArgsCommand

from bib.models import ZotItem
from orea.settings.server import Z_USER_ID, Z_COLLECTION, Z_API_KEY


class Command(NoArgsCommand):
	help = "a simple script to sync defc-db with zotero"
	def handle_noargs(self, **options):
		root = "https://api.zotero.org/users/"
		params = f"{Z_USER_ID}/collections/{Z_COLLECTION}/items/top?v=3&key={Z_API_KEY}"
		url = root+params+"&sort=dateModified&limit=100"
		try:
		    r = requests.get(url)
		except Exception:
		    sys.exit("aa! errors! The API didn´t response with a proper json-file")

		response = r.json()

		failed = []
		saved = []
		for x in response:
		    NewZotItem = ZotItem(zoterokey = x["data"]["key"],
		                      item_type =x["data"]["itemType"],
		                      author=x["data"]["creators"][0]["name"],
		                      title =x["data"]["title"],
		                      short_title = x["data"]["shortTitle"])
		    try:
		        NewZotItem.save()
		        saved.append(x['data'])
		    except Exception:
		        failed.append(x['data'])
		print(f'saved: {len(saved)} objects \nfailed: {len(failed)} objects')