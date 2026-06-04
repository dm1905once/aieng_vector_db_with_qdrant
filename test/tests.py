import json
import requests
from hstest import StageTest, CheckResult, dynamic_test

def get_collection_response():
    for host in ['127.0.0.1', 'localhost']:
        try:
            response = requests.get(f'http://{host}:6333/collections/arxiv_papers', timeout=3)
            if response.status_code == 200:
                return response
        except requests.ConnectionError:
            continue
    return None

class QdrantCollectionTest(StageTest):
    @dynamic_test
    def test_collection_exists(self):
        response = get_collection_response()
        if response is None:
            return CheckResult.wrong("Could not connect to Qdrant on localhost or 127.0.0.1 on port 6333")        

        try:
            data = response.json()
        except json.JSONDecodeError:
            return CheckResult.wrong("Response is not valid JSON.")

        expected_keys = {'status', 'time', 'result'}
        if not expected_keys.issubset(data.keys()):
            return CheckResult.wrong(f"Response JSON does not contain the expected keys: {expected_keys}")

        if data['status'] != 'ok':
            return CheckResult.wrong(f"Expected status 'ok', but got '{data['status']}'")

        result = data['result']
        config = result['config']
        if not isinstance(config, dict):
            return CheckResult.wrong("'config' is not a dictionary in 'result'")

        params = config.get('params')
        if not isinstance(params, dict):
            return CheckResult.wrong("'params' is missing or not a dictionary in 'config'")

        vectors = params.get('vectors')
        if not isinstance(vectors, dict):
            return CheckResult.wrong("'vectors' is missing or not a dictionary in 'params'")

        expected_vector_size = 1536
        expected_distance = 'Cosine'

        if vectors.get('size') != expected_vector_size:
            return CheckResult.wrong(
                f"Expected 'vectors.size' to be {expected_vector_size}, but got {vectors.get('size')}")
        if vectors.get('distance') != expected_distance:
            return CheckResult.wrong(
                f"Expected 'vectors.distance' to be '{expected_distance}', but got '{vectors.get('distance')}'")

        if result.get('points_count', 0) == 0:
            return CheckResult.wrong("The collection 'arxiv_papers' does not contain any vectors.")

        return CheckResult.correct()