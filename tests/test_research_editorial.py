import unittest
from agents.editorial import EditorialInputError, create_reel_draft
from agents.research import ResearchValidationError, build_research_pack

class ResearchEditorialTests(unittest.TestCase):
    def payload(self):
        return {"topic":"A practical guide","destination":"Ajmer","angle":"A useful local travel guide",
                "sources":[{"source_id":"S1","title":"Official page","publisher":"Tourism board",
                            "url":"https://tourism.example.org/ajmer","accessed_on":"2026-12-30"}],
                "claims":[{"claim_id":"C1","text":"Ajmer is the base for this guide.","source_ids":["S1"]}]}
    def test_example_template_is_blocked(self):
        payload=self.payload(); payload["example_only"]=True
        with self.assertRaises(ResearchValidationError): build_research_pack(payload)
    def test_research_pack_requires_sources(self):
        payload=self.payload(); payload["claims"][0]["source_ids"]=["MISSING"]
        with self.assertRaises(ResearchValidationError): build_research_pack(payload)
    def test_research_pack_rejects_invalid_url(self):
        payload=self.payload(); payload["sources"][0]["url"]="not-a-url"
        with self.assertRaises(ResearchValidationError): build_research_pack(payload)
    def test_editorial_claims_keep_source_mapping(self):
        draft=create_reel_draft(build_research_pack(self.payload()))
        scene=next(item for item in draft["scenes"] if item["purpose"]=="useful_fact")
        self.assertEqual(scene["claim_ids"],["C1"]); self.assertEqual(scene["source_ids"],["S1"])
        self.assertEqual(draft["source_manifest"][0]["source_id"],"S1")
    def test_editorial_rejects_uncleared_pack(self):
        with self.assertRaises(EditorialInputError): create_reel_draft({"editorial_ready":False})

if __name__ == "__main__": unittest.main()
