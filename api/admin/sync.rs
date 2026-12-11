use openkrillion::serve;
use vercel_runtime::{run, service_fn, Error, Request, Response, ResponseBody};

async fn handler(req: Request) -> Result<Response<ResponseBody>, Error> {
    serve(req, "/api/admin/sync").await
}

#[tokio::main]
async fn main() -> Result<(), Error> {
    run(service_fn(handler)).await
}
