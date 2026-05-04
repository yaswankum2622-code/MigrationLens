def recent_viewing_pipeline(collection, email):
    # V3 preview only: MongoDB aggregation patterns are not full V1 support.
    pipeline = [
        {"$match": {"email": email}},
        {
            "$lookup": {
                "from": "movies",
                "localField": "movie_id",
                "foreignField": "_id",
                "as": "movie",
            }
        },
        {"$match": {"genres": {"$elemMatch": {"$regex": "^Drama"}}}},
        {"$unwind": "$genres"},
        {"$sort": {"watched_at": -1}},
    ]
    return list(collection.aggregate(pipeline))


def regex_user_search(collection, term):
    # V3 preview only.
    return collection.find({"name": {"$regex": term, "$options": "i"}})


def object_lookup(collection, movie_id):
    return collection.find_one({"_id": ObjectId(movie_id), "profile": {"city": "Pune"}})


def text_search(collection, term):
    return collection.find({"$text": {"$search": term}, "genres": ["Drama", "Comedy"]})
