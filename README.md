[woofmatch-retest-quiz-flow-real-clicks.webm](https://github.com/user-attachments/assets/eb0c36f2-894e-43d7-a719-a57f7ce3aa79)
# WoofMatch

Dog adoption site that matches you with a dog in a shelter near you. Take the quiz to
get matched, or skip it and pick a dog yourself.

Built with Python, Django, PostgreSQL, HTML/CSS, TypeScript and Docker.

## Inspiration
While watching the news, I came across a broadcast highlighting how many local dog 
shelters have reached maximum capacity, encouraging people to consider adopting if they can. 
This inspired me to build something that would not only help people find and adopt a dog from 
a local shelter based on their lifestyle and personality, but also ensure they understand the 
responsibilities that come with adopting a dog.

## How it works

- The quiz starts with a few questions about what adopting a dog involves, with the
  answer explained after each one.
- The rest of the quiz asks about your home, schedule and experience. Each dog gets a
  match percentage based on those answers (`adoption/matching.py`).
- You pick a city or share your location, and dogs are ranked by match and by how far
  their shelter is.
- The top matches are only suggestions, you can choose any dog from the full list.

Currently supports shelters in the GTA. The shelters are real but the dogs are sample
data for testing, see `adoption/data/`.

## Running it

With Docker:

```
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8000. The sample data is loaded on the first start.

Without Docker (uses SQLite unless the `POSTGRES_*` variables are set):

```
pip install -r requirements.txt
python manage.py migrate
python manage.py loadsample
python manage.py runserver
```

The frontend scripts are in `frontend/` and compile to `adoption/static/adoption/js`:

```
npm install
npm run build
```

## Tests

```
python manage.py test
```
