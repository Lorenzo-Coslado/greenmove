from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from .clients import clients
from .reservations import reservations
from .vehicules import vehicules

app = Flask(__name__)
app.register_blueprint(clients)
app.register_blueprint(reservations)
app.register_blueprint(vehicules)


@app.errorhandler(HTTPException)
def json_error(error):
    response = error.get_response()
    response.data = jsonify(error=error.description).data
    response.content_type = "application/json"
    return response


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
