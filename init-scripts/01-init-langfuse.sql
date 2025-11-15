#!/bin/bash
# Langfuse PostgreSQL 数据库初始化脚本

set -e

echo "开始初始化 Langfuse PostgreSQL 数据库..."

# 创建必要的扩展
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    -- 启用必要的扩展
    CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
    CREATE EXTENSION IF NOT EXISTS "pg_trgm";
    CREATE EXTENSION IF NOT EXISTS "btree_gin";
    CREATE EXTENSION IF NOT EXISTS "btree_gist";
    
    -- 创建时区函数
    CREATE OR REPLACE FUNCTION timezone_safe(timestamp with time zone, text)
    RETURNS timestamp with time zone AS \$\$
    BEGIN
        RETURN timezone_safe(\$1, \$2);
    EXCEPTION
        WHEN invalid_time_zone THEN
            RETURN \$1;
    END;
    \$\$ LANGUAGE plpgsql IMMUTABLE;
    
    -- 创建性能优化函数
    CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS \$\$
    BEGIN
        NEW.updated_at = NOW();
        RETURN NEW;
    END;
    \$\$ LANGUAGE plpgsql;
    
    -- 创建索引优化函数
    CREATE OR REPLACE FUNCTION create_indexes_if_not_exists()
    RETURNS void AS \$\$
    DECLARE
        index_name text;
        sql_statement text;
    BEGIN
        -- 基础表索引将在应用启动时通过 Prisma 创建
        -- 这里可以添加额外的性能索引
        
        -- 用户相关索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_users_email') THEN
            CREATE INDEX idx_users_email ON "User"(email);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_users_created_at') THEN
            CREATE INDEX idx_users_created_at ON "User"(created_at);
        END IF;
        
        -- 项目相关索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_projects_user_id') THEN
            CREATE INDEX idx_projects_user_id ON "Project"(userId);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_projects_created_at') THEN
            CREATE INDEX idx_projects_created_at ON "Project"(created_at);
        END IF;
        
        -- 跟踪相关索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_traces_project_id') THEN
            CREATE INDEX idx_traces_project_id ON "Trace"(projectId);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_traces_created_at') THEN
            CREATE INDEX idx_traces_created_at ON "Trace"(created_at);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_traces_user_id') THEN
            CREATE INDEX idx_traces_user_id ON "Trace"(userId);
        END IF;
        
        -- 观察相关索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_observations_trace_id') THEN
            CREATE INDEX idx_observations_trace_id ON "Observation"(traceId);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_observations_created_at') THEN
            CREATE INDEX idx_observations_created_at ON "Observation"(created_at);
        END IF;
        
        -- 评分相关索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_scores_project_id') THEN
            CREATE INDEX idx_scores_project_id ON "Score"(projectId);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_scores_created_at') THEN
            CREATE INDEX idx_scores_created_at ON "Score"(created_at);
        END IF;
        
        -- 事件相关索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_events_project_id') THEN
            CREATE INDEX idx_events_project_id ON "Event"(projectId);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_events_created_at') THEN
            CREATE INDEX idx_events_created_at ON "Event"(created_at);
        END IF;
        
        -- 复合索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_traces_project_created') THEN
            CREATE INDEX idx_traces_project_created ON "Trace"(projectId, created_at);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_observations_trace_created') THEN
            CREATE INDEX idx_observations_trace_created ON "Observation"(traceId, created_at);
        END IF;
        
        -- GIN 索引用于 JSON 搜索
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_traces_metadata_gin') THEN
            CREATE INDEX idx_traces_metadata_gin ON "Trace" USING gin(metadata);
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_observations_metadata_gin') THEN
            CREATE INDEX idx_observations_metadata_gin ON "Observation" USING gin(metadata);
        END IF;
        
        -- 全文搜索索引
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_traces_name_fts') THEN
            CREATE INDEX idx_traces_name_fts ON "Trace" USING gin(to_tsvector('english', name));
        END IF;
        
        IF NOT EXISTS (SELECT 1 FROM pg_indexes WHERE indexname = 'idx_observations_name_fts') THEN
            CREATE INDEX idx_observations_name_fts ON "Observation" USING gin(to_tsvector('english', name));
        END IF;
        
    END;
    \$\$ LANGUAGE plpgsql;
    
    -- 创建清理函数
    CREATE OR REPLACE FUNCTION cleanup_old_data()
    RETURNS void AS \$\$
    DECLARE
        cutoff_date timestamp with time zone;
    BEGIN
        -- 删除90天前的数据 (可配置)
        cutoff_date := NOW() - INTERVAL '90 days';
        
        -- 清理旧的跟踪数据
        DELETE FROM "Trace" WHERE created_at < cutoff_date;
        
        -- 清理旧的观察数据
        DELETE FROM "Observation" WHERE created_at < cutoff_date;
        
        -- 清理旧的评分数据
        DELETE FROM "Score" WHERE created_at < cutoff_date;
        
        -- 清理旧的事件数据
        DELETE FROM "Event" WHERE created_at < cutoff_date;
        
        -- 清理会话数据
        DELETE FROM "Session" WHERE created_at < cutoff_date;
        
        -- 清理API密钥使用日志
        DELETE FROM "ApiKey" WHERE created_at < cutoff_date AND revoked = true;
        
        -- 清理审计日志
        DELETE FROM "AuditLog" WHERE createdAt < cutoff_date;
        
        -- 清理慢查询日志 (如果存在)
        DELETE FROM "SlowQuery" WHERE createdAt < cutoff_date;
        
        -- 清理错误日志 (如果存在)
        DELETE FROM "ErrorLog" WHERE createdAt < cutoff_date;
        
        -- 清理性能指标 (如果存在)
        DELETE FROM "PerformanceMetric" WHERE createdAt < cutoff_date;
        
        -- 清理用户反馈 (如果存在)
        DELETE FROM "UserFeedback" WHERE createdAt < cutoff_date;
        
    END;
    \$\$ LANGUAGE plpgsql;
    
    -- 创建性能监控视图
    CREATE OR REPLACE VIEW v_project_stats AS
    SELECT 
        p.id as project_id,
        p.name as project_name,
        p.userId as user_id,
        COUNT(DISTINCT t.id) as total_traces,
        COUNT(DISTINCT o.id) as total_observations,
        COUNT(DISTINCT s.id) as total_scores,
        COUNT(DISTINCT e.id) as total_events,
        AVG(t.duration) as avg_trace_duration,
        MAX(t.created_at) as last_activity,
        p.created_at as project_created_at
    FROM "Project" p
    LEFT JOIN "Trace" t ON p.id = t.projectId
    LEFT JOIN "Observation" o ON t.id = o.traceId
    LEFT JOIN "Score" s ON p.id = s.projectId
    LEFT JOIN "Event" e ON p.id = e.projectId
    GROUP BY p.id, p.name, p.userId, p.created_at;
    
    -- 创建用户统计视图
    CREATE OR REPLACE VIEW v_user_stats AS
    SELECT 
        u.id as user_id,
        u.email,
        u.name,
        COUNT(DISTINCT p.id) as total_projects,
        COUNT(DISTINCT t.id) as total_traces,
        COUNT(DISTINCT o.id) as total_observations,
        SUM(t.duration) as total_duration,
        AVG(t.duration) as avg_duration,
        u.created_at as user_created_at,
        u.lastSignInAt as last_sign_in
    FROM "User" u
    LEFT JOIN "Project" p ON u.id = p.userId
    LEFT JOIN "Trace" t ON p.id = t.projectId
    LEFT JOIN "Observation" o ON t.id = o.traceId
    GROUP BY u.id, u.email, u.name, u.created_at, u.lastSignInAt;
    
    -- 创建表统计视图
    CREATE OR REPLACE VIEW v_table_stats AS
    SELECT 
        schemaname,
        tablename,
        n_tup_ins as inserts,
        n_tup_upd as updates,
        n_tup_del as deletes,
        n_live_tup as live_tuples,
        n_dead_tup as dead_tuples,
        last_vacuum,
        last_autovacuum,
        last_analyze,
        last_autoanalyze
    FROM pg_stat_user_tables
    ORDER BY n_live_tup DESC;
    
    -- 创建索引统计视图
    CREATE OR REPLACE VIEW v_index_stats AS
    SELECT 
        schemaname,
        tablename,
        indexname,
        idx_scan as index_scans,
        idx_tup_read as tuples_read,
        idx_tup_fetch as tuples_fetched
    FROM pg_stat_user_indexes
    ORDER BY idx_scan DESC;
    
    -- 创建数据库维护任务
    SELECT cron.schedule('cleanup-old-data', '0 2 * * *', 'SELECT cleanup_old_data();');
    SELECT cron.schedule('update-table-stats', '0 1 * * *', 'ANALYZE;');
    SELECT cron.schedule('vacuum-tables', '0 3 * * 0', 'VACUUM ANALYZE;');
    
    -- 创建数据库用户 (如果需要)
    -- CREATE USER langfuse_readonly WITH PASSWORD 'readonly_password';
    -- GRANT CONNECT ON DATABASE langfuse TO langfuse_readonly;
    -- GRANT USAGE ON SCHEMA public TO langfuse_readonly;
    -- GRANT SELECT ON ALL TABLES IN SCHEMA public TO langfuse_readonly;
    
    -- 设置数据库参数优化
    ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
    ALTER SYSTEM SET log_statement = 'none';
    ALTER SYSTEM SET log_min_duration_statement = 1000;
    ALTER SYSTEM SET log_checkpoints = on;
    ALTER SYSTEM SET log_connections = on;
    ALTER SYSTEM SET log_disconnections = on;
    ALTER SYSTEM SET log_lock_waits = on;
    ALTER SYSTEM SET log_temp_files = 0;
    
    -- 刷新配置
    SELECT pg_reload_conf();
    
EOSQL

echo "Langfuse PostgreSQL 数据库初始化完成!"

# 等待数据库完全启动
sleep 5

echo "执行索引优化..."
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" -c "SELECT create_indexes_if_not_exists();"

echo "数据库初始化脚本执行完成!"