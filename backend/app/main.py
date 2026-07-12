import os
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from alembic.config import Config as AlembicConfig
from alembic import command

from .routes import api_router
from .scheduler import setup_scheduler
from .config import settings
from .logging_config import logger
from .rate_limiter import configure_limiters, RateLimitMiddleware, get_limiter
from .security import SecurityHeadersMiddleware

app = FastAPI(
    title='ENT Trend Detection',
    version='1.0.0',
    docs_url='/api/docs' if settings.environment != 'production' else None,
    redoc_url='/api/redoc' if settings.environment != 'production' else None,
)

# Add security headers middleware (must be first)
app.add_middleware(SecurityHeadersMiddleware)

# Add rate limiting middleware
app.add_middleware(RateLimitMiddleware, limiter=get_limiter())

# Configure CORS with restricted origins
origins = [o.strip() for o in settings.allowed_origins.split(',') if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'HEAD', 'OPTIONS'],
    allow_headers=['content-type', 'x-api-key', 'x-request-id'],
    max_age=settings.cors_max_age,
)


# Exception handlers
@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error('Unhandled exception', extra={'path': str(request.url), 'error': str(exc)}, exc_info=True)
    return JSONResponse(
        status_code=500,
        content={'detail': 'Internal server error', 'request_id': request.headers.get('x-request-id')}
    )


app.include_router(api_router, prefix='/api')


@app.on_event('startup')
async def startup_event():
    """Application startup handler."""
    logger.info('Startup initiated', extra={
        'environment': settings.environment,
        'debug': settings.debug,
        'features': {
            'pubmed_verification': settings.enable_pubmed_verification,
            'email_alerts': settings.enable_email_alerts,
            'sse_stream': settings.enable_sse_stream,
        }
    })

    try:
        # Run Alembic migrations (handles table creation)
        alembic_cfg = AlembicConfig('alembic.ini')
        command.upgrade(alembic_cfg, 'head')
        logger.info('Database initialized and migrations completed')

        # Configure rate limiters
        limiter_config = {
            'rate_limit_collect': settings.rate_limit_collect,
            'rate_limit_assess': settings.rate_limit_assess,
            'rate_limit_items': settings.rate_limit_items,
            'rate_limit_alerts': settings.rate_limit_alerts,
            'rate_limit_pubmed': settings.rate_limit_pubmed,
        }
        configure_limiters(limiter_config)
        logger.info('Rate limiters configured')

        # Setup background scheduler
        setup_scheduler(app)
        logger.info('Scheduler initialized')

        logger.info('Application startup completed successfully')

    except Exception as e:
        logger.error('Application startup failed', exc_info=True)
        raise


@app.on_event('shutdown')
async def shutdown_event():
    """Application shutdown handler."""
    logger.info('Shutdown initiated')

    try:
        if hasattr(app.state, 'scheduler'):
            app.state.scheduler.shutdown(wait=True)
            logger.info('Scheduler shut down')
    except Exception as e:
        logger.error('Error during shutdown', exc_info=True)

    logger.info('Application shutdown completed')


@app.get('/')
def root():
    return {'message': 'ENT Trend Detection API', 'version': '1.0.0'}
