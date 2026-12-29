# ISD HR Advanced (`isd_hr_adv`)

Extra features for the Odoo 18 Employees app (`hr`). It adds to the app, it is not a separate app.

## Department rates

1. Employees > Departments > open a department.
2. Tick **Rate** (under Color). A token is filled in: keep it, press **Generate Token**, or type your own (at least 16 characters).
3. Save. The **API Link** shows, and a **Rates** button appears next to Plans. It lists the rates, newest first, with the average.

Only HR officers (Employees / Officer) see the token and the rates.

## API

`POST {API Link}` — for example `https://your-odoo.com/api/isd_hr_adv/department/5/rates`

Token: header `Authorization: Bearer <token>`, or header `X-Api-Token: <token>`, or field `token` in the body.

Body as JSON (or as a form):

| Field | Required | Type |
|---|---|---|
| `title` | yes | text, up to 255 characters |
| `description` | no | text, up to 10,000 characters |
| `rate` | yes | number, 0 or more |

The created date is set by Odoo.

```bash
curl -X POST 'https://your-odoo.com/api/isd_hr_adv/department/5/rates' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <token>' \
  -d '{"title": "Good service", "description": "Fast and kind", "rate": 4.5}'
```

Answers:

| Status | When |
|---|---|
| 201 | Created: `{"success": true, "data": {"id", "department_id", "department", "area", "title", "description", "rate", "created_date"}}` (`created_date` in UTC) |
| 400 | Missing or wrong field: `{"success": false, "error": "..."}` |
| 401 | Wrong or missing token |
| 404 | No such department, or Rate is not ticked |

### By area (PhotoApp)

The PhotoApp knows the area (Khu vực) ID of the portal, not the department. Type that ID in **Connect Area** on the department (for example `123`). One area goes to one department only. The app then posts to the **Area API Link**:

`POST https://your-odoo.com/api/isd_hr_adv/area/123/rates`

The department name is added to the title: `"Booth 01"` is saved as `"Booth 01 - Lotte Phan Thiết"`. Same token, body and answers as above, using the token of the department connected to that area (several departments may use the same token). `data.area` gives the area back. An area that is not connected, or whose department has Rate unticked, answers 404.

Browsers may call it from any site (CORS is open). A token put in a web page can be read by anyone who opens that page, so for a public site send the rate from its server.
